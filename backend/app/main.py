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
from urllib.parse import unquote
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles

from .analysis_store import AnalysisStore, PostgresStore

ROOT = Path(__file__).resolve().parents[2]
CAPTURE_MAGIC = {bytes.fromhex(value) for value in (
    "a1b2c3d4", "d4c3b2a1", "a1b23c4d", "4d3cb2a1", "0a0d0d0a")}
LOGGER = logging.getLogger(__name__)
BEARER = HTTPBearer(auto_error=False)


def sanitize_capture_name(raw: str) -> str | None:
    decoded = unquote(raw).replace("\\", "/")
    name = "".join(ch for ch in Path(decoded).name if ord(ch) >= 32 and ord(ch) != 127).strip()
    if not name or name in {".", ".."}:
        return None
    return name[:160]


def run_analysis(capture: Path) -> str:
    output = capture.with_name("result.json")
    subprocess.run([sys.executable, str(ROOT / "scripts/analyze-capture.py"),
                    str(capture), "--output", str(output)], cwd=ROOT, check=True)
    return output.read_text(encoding="utf-8")


def create_app(*, token=None, max_upload_bytes=512 * 1024 * 1024, analyze=run_analysis, db_path=None,
               frontend_dir=None):
    @asynccontextmanager
    async def lifespan(app):
        secret = token if token is not None else os.getenv("IOT_API_TOKEN")
        if not secret or not secret.strip():
            raise RuntimeError("Set IOT_API_TOKEN before starting the API")
        app.state.token_digest = hashlib.sha256(secret.encode()).digest()
        path = db_path or os.getenv("IOT_ANALYSIS_DB")
        dsn = os.getenv("IOT_POSTGRES_DSN") if db_path is None else None
        if dsn and path:
            raise RuntimeError("Choose IOT_ANALYSIS_DB or IOT_POSTGRES_DSN")
        if dsn:
            app.state.store = PostgresStore(dsn, max_pending=4, max_results=8)
        else:
            path = Path(path) if path else ROOT / "data/interim/analyses.sqlite3"
            app.state.store = AnalysisStore(path, max_pending=4, max_results=8)
        app.state.store.initialize()
        with ThreadPoolExecutor(max_workers=1, thread_name_prefix="capture-analysis") as worker:
            app.state.worker = worker
            yield

    def authorize(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(BEARER)):
        if credentials is None or not compare_digest(
            hashlib.sha256(credentials.credentials.encode()).digest(), request.app.state.token_digest
        ):
            raise HTTPException(401, "Invalid or missing bearer token", headers={"WWW-Authenticate": "Bearer"})

    app = FastAPI(title="IoT Capture Analysis", lifespan=lifespan)
    api = APIRouter(dependencies=[Depends(authorize)])

    def work(store, job_id, capture, directory):
        try:
            with directory:
                store.set_status(job_id, "running")
                result = analyze(capture)
            store.finish(job_id, result)
        except Exception:
            LOGGER.exception("Capture analysis failed for job %s", job_id)
            store.finish(job_id, None)

    @api.get("/analyses")
    def list_analyses(request: Request):
        return request.app.state.store.list_recent()

    @api.post("/analyses", status_code=202)
    async def submit(request: Request, response: Response, x_capture_name: str = Header()):
        if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/octet-stream":
            raise HTTPException(415, "Send the raw capture as application/octet-stream")
        decoded_name = unquote(x_capture_name)
        if "16-09-25" in x_capture_name or "16-09-25" in decoded_name:
            raise HTTPException(400, "The reserved test capture is excluded")
        job_id = uuid4()
        store = request.app.state.store
        if not store.reserve(job_id, capture_name=sanitize_capture_name(x_capture_name)):
            raise HTTPException(429, "Analysis queue is full")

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
            store.set_status(job_id, "queued")
            request.app.state.worker.submit(work, store, job_id, capture, directory)
            submitted = True
        finally:
            if not submitted:
                try:
                    store.discard(job_id)
                finally:
                    if directory is not None:
                        directory.cleanup()
        response.headers["Location"] = f"/analyses/{job_id}"
        return {"id": str(job_id), "status": "queued"}

    def get_job(request, job_id, *, include_result=False):
        job = request.app.state.store.get(job_id, include_result=include_result)
        if job is None:
            raise HTTPException(404, "Analysis not found")
        return job

    @api.get("/analyses/{job_id}")
    def status(job_id: UUID, request: Request):
        job = get_job(request, job_id)
        result = {"id": str(job_id), "status": job["status"]}
        if job["status"] == "failed":
            result["error"] = job["error"]
        return result

    def completed_job(job_id, request, *, include_result=False):
        job = get_job(request, job_id, include_result=include_result)
        if job["status"] != "completed":
            raise HTTPException(409, "Analysis result is unavailable")
        return job

    @api.get("/analyses/{job_id}/result")
    def result(job_id: UUID, request: Request):
        job = completed_job(job_id, request, include_result=True)
        return Response(job["result"], media_type="application/json")

    @api.get("/analyses/{job_id}/devices")
    def devices(job_id: UUID, request: Request):
        completed_job(job_id, request)
        return request.app.state.store.devices(job_id)

    @api.get("/analyses/{job_id}/alerts")
    def alerts(job_id: UUID, request: Request, mac: str | None = None):
        completed_job(job_id, request)
        return request.app.state.store.alerts(job_id, mac)

    app.include_router(api)
    if frontend_dir is not None:
        app.include_router(api, prefix="/api", include_in_schema=False)
        app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="panel")
    return app


app = create_app(frontend_dir=ROOT / "frontend/dist" if os.getenv("IOT_SERVE_PANEL") == "1" else None)
