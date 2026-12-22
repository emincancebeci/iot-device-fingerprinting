import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, sleep
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app.main import create_app


UPLOAD_HEADERS = {"X-Capture-Name": "sample.pcap", "Content-Type": "application/octet-stream"}
HEADERS = UPLOAD_HEADERS | {"Authorization": "Bearer testing-token"}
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
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db_path = Path(directory.name) / "analyses.sqlite3"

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

        with TestClient(create_app(token="testing-token", max_upload_bytes=16, analyze=analyze,
                                   db_path=self.db_path)) as client:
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
                for endpoint in ("/alerts", "/devices"):
                    self.assertEqual(client.get(path + endpoint, headers=HEADERS).status_code, 409)
            finally:
                release.set()
            self.assertEqual(wait_for_terminal(client, path)["status"], "completed")
            self.assertEqual(client.get(path + "/result", headers=HEADERS).json(), {"windows": []})
            self.assertEqual(len(captures), 1)
            self.assertFalse(captures[0].exists())

    def test_alert_and_device_endpoints_use_persisted_decisions(self):
        mac = "02:00:00:00:00:12"
        data = {"candidate": "local", "threshold": 0.5, "windows": [
            {"mac": mac, "window_start_utc": "2020-10-10T10:10:00+00:00", "status": "unknown_candidate",
             "confidence": 0.49, "label": None, "packet_count": 7}
        ]}
        options = dict(token="testing-token", db_path=self.db_path)
        with TestClient(create_app(**options, analyze=lambda _: json.dumps(data))) as client:
            path = client.post("/analyses", headers=HEADERS, content=PAYLOAD).headers["Location"]
            self.assertEqual(wait_for_terminal(client, path)["status"], "completed")
        with TestClient(create_app(**options)) as client:
            for endpoint in ("/alerts", "/devices"):
                self.assertEqual(client.get(path + endpoint).status_code, 401)
                self.assertEqual(client.get(f"/analyses/{uuid4()}" + endpoint, headers=HEADERS).status_code, 404)
            self.assertEqual(client.get(path + "/devices", headers=HEADERS).json()[0]["unknown"], 1)
            alerts = client.get(path + "/alerts", headers=HEADERS).json()
            self.assertEqual(len(alerts), 1)
            self.assertEqual(alerts[0]["mac"], mac)
            self.assertEqual(client.get(path + "/alerts?mac=other", headers=HEADERS).json(), [])
            self.assertEqual(client.get(path + "/result", headers=HEADERS).json(), data)
            recent = client.get("/analyses", headers=HEADERS).json()
            self.assertEqual(len(recent), 1)
            self.assertEqual(recent[0]["capture_name"], "sample.pcap")
            self.assertEqual((recent[0]["device_count"], recent[0]["alert_count"]), (1, 1))
            self.assertEqual(recent[0]["status"], "completed")
            self.assertIsNotNone(recent[0]["finished_at_utc"])

    def test_inconsistent_threshold_fails_without_partial_records(self):
        report = {"threshold": 0.5, "candidate": "local", "windows": [
            {"mac": "test", "window_start_utc": "2020-10-10T10:10:00+00:00",
             "status": "unknown_candidate", "confidence": 0.5}
        ]}
        with TestClient(create_app(token="testing-token", db_path=self.db_path,
                                   analyze=lambda _: json.dumps(report))) as client:
            with self.assertLogs("backend.app.main", level="ERROR"):
                path = client.post("/analyses", headers=HEADERS, content=PAYLOAD).headers["Location"]
                self.assertEqual(wait_for_terminal(client, path)["status"], "failed")
            self.assertEqual(client.get(path + "/alerts", headers=HEADERS).status_code, 409)

    def test_failed_job_returns_generic_error_without_a_result(self):
        def analyze(path):
            raise subprocess.CalledProcessError(2, "internal command")

        with TestClient(create_app(token="testing-token", analyze=analyze, db_path=self.db_path)) as client:
            with self.assertLogs("backend.app.main", level="ERROR"):
                queued = client.post("/analyses", headers=HEADERS, content=PAYLOAD)
                self.assertEqual(queued.status_code, 202)
                path = queued.headers["Location"]
                state = wait_for_terminal(client, path)
            self.assertEqual(state["status"], "failed")
            self.assertEqual(state["error"], "capture_analysis_failed")
            self.assertEqual(client.get(path + "/result", headers=HEADERS).status_code, 409)

    def test_restart_keeps_completed_results_and_marks_interrupted_jobs(self):
        first = create_app(token="testing-token", analyze=lambda _: '{"windows": []}', db_path=self.db_path)
        with TestClient(first) as client:
            response = client.post("/analyses", headers=HEADERS, content=PAYLOAD)
            self.assertEqual(response.status_code, 202)
            path = response.headers["Location"]
            self.assertEqual(wait_for_terminal(client, path)["status"], "completed")
        store = first.state.store
        interrupted = {state: uuid4() for state in ("uploading", "queued", "running")}
        for state, job_id in interrupted.items():
            self.assertTrue(store.reserve(job_id))
            store.set_status(job_id, state)

        def must_not_rerun(_):
            self.fail("An interrupted capture was replayed")

        with TestClient(create_app(token="testing-token", analyze=must_not_rerun, db_path=self.db_path)) as client:
            self.assertEqual(client.get(path, headers=HEADERS).json()["status"], "completed")
            self.assertEqual(client.get(path + "/result", headers=HEADERS).json(), {"windows": []})
            self.assertEqual(client.get(f"/analyses/{interrupted['uploading']}", headers=HEADERS).status_code, 404)
            for state in ("queued", "running"):
                response = client.get(f"/analyses/{interrupted[state]}", headers=HEADERS)
                self.assertEqual(response.json()["status"], "failed")
                self.assertEqual(response.json()["error"], "analysis_interrupted")

    def test_packaged_panel_keeps_both_api_paths_authenticated(self):
        dist = self.db_path.parent / "dist"
        dist.mkdir()
        (dist / "index.html").write_text("<h1>Panel fixture</h1>", encoding="utf-8")
        with TestClient(create_app(token="testing-token", analyze=lambda _: '{"windows": []}',
                                   db_path=self.db_path, frontend_dir=dist)) as client:
            self.assertIn("Panel fixture", client.get("/").text)
            queued = client.post("/api/analyses", headers=HEADERS, content=PAYLOAD)
            self.assertEqual(queued.status_code, 202)
            path = queued.headers["Location"]
            self.assertEqual(wait_for_terminal(client, "/api" + path)["status"], "completed")
            expected = {
                "": {"id": queued.json()["id"], "status": "completed"},
                "/result": {"windows": []}, "/devices": [], "/alerts": [],
            }
            for prefix in ("", "/api"):
                for suffix, body in expected.items():
                    url = prefix + path + suffix
                    with self.subTest(url=url):
                        response = client.get(url, headers=HEADERS)
                        self.assertEqual(response.status_code, 200)
                        self.assertEqual(response.json(), body)

                for auth in ({}, {"Authorization": "Bearer wrong-token"}):
                    with self.subTest(list_recent=prefix, token_present=bool(auth)):
                        self.assertEqual(client.get(prefix + "/analyses", headers=auth).status_code, 401)
                    with self.subTest(upload=prefix, token_present=bool(auth)):
                        response = client.post(prefix + "/analyses", headers=UPLOAD_HEADERS | auth, content=PAYLOAD)
                        self.assertEqual(response.status_code, 401)
                    for suffix in expected:
                        with self.subTest(url=prefix + path + suffix, token_present=bool(auth)):
                            self.assertEqual(client.get(prefix + path + suffix, headers=auth).status_code, 401)
                listed = client.get(prefix + "/analyses", headers=HEADERS)
                self.assertEqual(listed.status_code, 200)
                self.assertEqual([item["id"] for item in listed.json()], [queued.json()["id"]])

    def test_recent_list_sanitizes_capture_names_and_blocks_encoded_test_name(self):
        with TestClient(create_app(token="testing-token", analyze=lambda _: '{"windows": []}',
                                   db_path=self.db_path)) as client:
            encoded_test = HEADERS | {"X-Capture-Name": "16%2D09%2D25.pcap"}
            self.assertEqual(client.post("/analyses", headers=encoded_test, content=PAYLOAD).status_code, 400)
            tricky = HEADERS | {"X-Capture-Name": "..%2Fev%20a%C4%9F%C4%B1%2Fdeneme%201.pcapng"}
            queued = client.post("/analyses", headers=tricky, content=PAYLOAD)
            self.assertEqual(queued.status_code, 202)
            self.assertEqual(wait_for_terminal(client, queued.headers["Location"])["status"], "completed")
            recent = client.get("/analyses", headers=HEADERS).json()
            self.assertEqual(recent[0]["capture_name"], "deneme 1.pcapng")
