import subprocess
import unittest
from threading import Event
from time import monotonic, sleep

from fastapi.testclient import TestClient

from backend.app.main import create_app


HEADERS = {"Authorization": "Bearer testing-token", "X-Capture-Name": "sample.pcap",
           "Content-Type": "application/octet-stream"}
PAYLOAD = bytes.fromhex("d4c3b2a1") + b"fixture"


def wait_for_terminal(client, url):
    deadline = monotonic() + 5
    while monotonic() < deadline:
        state = client.get(url, headers=HEADERS).json()
        if state["status"] in {"completed", "failed"}:
            return state
        sleep(0.02)
    raise AssertionError("Analysis did not finish")


class AnalysisAPITest(unittest.TestCase):
    def test_background_processing_auth_and_upload_validation(self):
        started, release = Event(), Event()
        captures = []

        def analyze(path):
            captures.append(path)
            if path.read_bytes() != PAYLOAD:
                raise ValueError("Capture bytes changed")
            started.set()
            release.wait(5)
            return '{"windows": []}'

        with TestClient(create_app(token="testing-token", max_upload_bytes=16, analyze=analyze)) as client:
            self.assertEqual(client.post("/analyses", content=PAYLOAD).status_code, 401)
            self.assertEqual(client.post("/analyses", headers=HEADERS, content=b"wrong").status_code, 400)
            oversized = iter([PAYLOAD, b"x" * 16])
            self.assertEqual(client.post("/analyses", headers=HEADERS, content=oversized).status_code, 413)
            test_headers = HEADERS | {"X-Capture-Name": "16-09-25.pcap"}
            self.assertEqual(client.post("/analyses", headers=test_headers, content=PAYLOAD).status_code, 400)
            try:
                queued = client.post("/analyses", headers=HEADERS, content=PAYLOAD)
                self.assertEqual(queued.status_code, 202)
                path = queued.headers["Location"]
                self.assertTrue(started.wait(2))
                self.assertEqual(client.get(path).status_code, 401)
                self.assertEqual(client.get(path, headers=HEADERS).json()["status"], "running")
                self.assertEqual(client.get(path + "/result", headers=HEADERS).status_code, 409)
            finally:
                release.set()
            self.assertEqual(wait_for_terminal(client, path)["status"], "completed")
            self.assertEqual(client.get(path + "/result", headers=HEADERS).json(), {"windows": []})
            self.assertEqual(len(captures), 1)
            self.assertFalse(captures[0].exists())

    def test_failed_job_returns_generic_error_without_a_result(self):
        def analyze(path):
            raise subprocess.CalledProcessError(2, "internal command")

        with TestClient(create_app(token="testing-token", analyze=analyze)) as client:
            with self.assertLogs("backend.app.main", level="ERROR"):
                queued = client.post("/analyses", headers=HEADERS, content=PAYLOAD)
                self.assertEqual(queued.status_code, 202)
                path = queued.headers["Location"]
                state = wait_for_terminal(client, path)
            self.assertEqual(state["status"], "failed")
            self.assertEqual(state["error"], "capture_analysis_failed")
            self.assertEqual(client.get(path + "/result", headers=HEADERS).status_code, 409)
