import hashlib
import logging
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path
from secrets import compare_digest
from tempfile import TemporaryDirectory
from threading import Lock
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

ROOT = Path(__file__).resolve().parents[2]
CAPTURE_MAGIC = {bytes.fromhex(value) for value in (
    "a1b2c3d4", "d4c3b2a1", "a1b23c4d", "4d3cb2a1", "0a0d0d0a")}
LOGGER = logging.getLogger(__name__)
BEARER = HTTPBearer(auto_error=False)


def run_analysis(capture: Path) -> str:
    output = capture.with_name("result.json")
    subprocess.run([sys.executable, str(ROOT / "scripts/analyze-capture.py"),
                    str(capture), "--output", str(output)], cwd=ROOT, check=True)
    return output.read_text(encoding="utf-8")


def create_app(*, token=None, max_upload_bytes=512 * 1024 * 1024, analyze=run_analysis):
    jobs = {}
    lock = Lock()
    max_pending, max_results = 4, 8

    @asynccontextmanager
    async def lifespan(app):
        secret = token if token is not None else os.getenv("IOT_API_TOKEN")
        if not secret or not secret.strip():
            raise RuntimeError("Set IOT_API_TOKEN before starting the API")
        app.state.token_digest = hashlib.sha256(secret.encode()).digest()
        with ThreadPoolExecutor(max_workers=1, thread_name_prefix="capture-analysis") as worker:
            app.state.worker = worker
            yield

    def authorize(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(BEARER)):
        if credentials is None or not compare_digest(
            hashlib.sha256(credentials.credentials.encode()).digest(), request.app.state.token_digest
        ):
            raise HTTPException(401, "Invalid or missing bearer token", headers={"WWW-Authenticate": "Bearer"})

    app = FastAPI(title="IoT Capture Analysis", lifespan=lifespan, dependencies=[Depends(authorize)])

    def finish(job_id, status, result=None):
        with lock:
            jobs.pop(job_id)
            jobs[job_id] = {"status": status, "result": result}
            completed = [key for key, job in jobs.items() if job["status"] in {"completed", "failed"}]
            for key in completed[:-max_results]:
                del jobs[key]

    def work(job_id, capture, directory):
        with lock:
            jobs[job_id] = {"status": "running"}
        result = None
        try:
            result = analyze(capture)
        except Exception:
            LOGGER.exception("Capture analysis failed for job %s", job_id)
        finally:
            try:
                directory.cleanup()
            finally:
                finish(job_id, "completed" if result is not None else "failed", result)

    @app.post("/analyses", status_code=202)
    async def submit(request: Request, response: Response, x_capture_name: str = Header()):
        if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/octet-stream":
            raise HTTPException(415, "Send the raw capture as application/octet-stream")
        if "16-09-25" in x_capture_name:
            raise HTTPException(400, "The reserved test capture is excluded")
        job_id = uuid4()
        with lock:
            if sum(job["status"] in {"uploading", "queued", "running"} for job in jobs.values()) >= max_pending:
                raise HTTPException(429, "Analysis queue is full")
            jobs[job_id] = {"status": "uploading"}

        directory = None
        submitted = False
        try:
            directory = TemporaryDirectory(prefix="iot-analysis-")
            capture = Path(directory.name) / "capture.pcap"
            size = 0
            with capture.open("w+b") as stream:
                async for chunk in request.stream():
                    size += len(chunk)
                    if size > max_upload_bytes:
                        raise HTTPException(413, "Capture exceeds the upload limit")
                    stream.write(chunk)
                stream.seek(0)
                if stream.read(4) not in CAPTURE_MAGIC:
                    raise HTTPException(400, "Expected a PCAP or PCAPNG capture")
            with lock:
                jobs[job_id] = {"status": "queued"}
            request.app.state.worker.submit(work, job_id, capture, directory)
            submitted = True
        finally:
            if not submitted:
                with lock:
                    jobs.pop(job_id, None)
                if directory is not None:
                    directory.cleanup()
        response.headers["Location"] = f"/analyses/{job_id}"
        return {"id": str(job_id), "status": "queued"}

    def get_job(job_id):
        with lock:
            job = jobs.get(job_id)
        if job is None or job["status"] == "uploading":
            raise HTTPException(404, "Analysis not found")
        return job

    @app.get("/analyses/{job_id}")
    def status(job_id: UUID):
        job = get_job(job_id)
        result = {"id": str(job_id), "status": job["status"]}
        if job["status"] == "failed":
            result["error"] = "capture_analysis_failed"
        return result

    @app.get("/analyses/{job_id}/result")
    def result(job_id: UUID):
        job = get_job(job_id)
        if job["status"] != "completed":
            raise HTTPException(409, "Analysis result is unavailable")
        return Response(job["result"], media_type="application/json")

    return app


app = create_app()
