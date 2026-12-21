import json
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app.analysis_store import AnalysisStore, PostgresStore
from backend.app.main import create_app


class StoreChecks:
    def test_backfill_and_finish_keep_one_event_per_rejected_minute(self):
        mac = "02:00:00:00:00:ab"

        def row(minute, status, confidence=None):
            return {"mac": mac, "window_start_utc": f"2020-01-02T00:0{minute}:00+00:00",
                    "status": status, "confidence": confidence, "label": "Echo" if status == "known" else None}

        result = json.dumps({"candidate": "rf-test", "threshold": 0.5, "windows": [
            row(5, "boundary_window"), row(4, "unknown_candidate", 0.49), row(1, "known", 0.5),
            row(3, "unknown_candidate", 0.4), row(2, "insufficient_data"), row(0, "boundary_window"),
            row(2, "insufficient_data") | {"mac": "02:00:00:00:00:cd"},
        ]})
        store = self.store
        store.initialize()
        old, new = uuid4(), uuid4()
        with store.connect() as db:
            store.execute(db, "INSERT INTO analyses (id, status, result, finished_at) VALUES (?, 'completed', ?, 1)",
                          (str(old), result))
        store.initialize()
        self.assertTrue(store.reserve(new))
        store.finish(new, result)
        store.finish(new, result)
        store.initialize()
        for job in [old, new]:
            self.assertEqual(store.get(job, include_result=True)["result"], result)
            device, sparse = store.devices(job)
            self.assertEqual((device["known"], device["unknown"], device["unscored"]), (1, 2, 3))
            self.assertEqual(device["last_known_label"], "Echo")
            self.assertEqual(device["latest_status"], "unknown_candidate")
            self.assertEqual(device["confidence"], 0.49)
            self.assertIsNone(sparse["latest_utc"])
            self.assertEqual(store.alerts(job, sparse["mac"]), [])
            events = store.alerts(job, mac.upper())
            self.assertEqual([a["confidence"] for a in events], [0.49, 0.4])
            self.assertEqual(events[0], {"analysis_id": str(job), "mac": mac,
                                         "window_start_utc": "2020-01-02T00:04:00+00:00",
                                         "candidate": "rf-test", "reason": "low_confidence",
                                         "confidence": 0.49, "threshold": 0.5})
        later = uuid4()
        self.assertTrue(store.reserve(later))
        store.finish(later, None)
        self.assertIsNone(store.get(old))
        self.assertEqual(store.devices(old), [])
        self.assertEqual(store.alerts(old), [])
        self.assertEqual(len(store.alerts(new)), 2)

    def test_concurrent_limit_pruning_and_restart(self):
        store = self.store
        store.initialize()
        jobs = [uuid4() for _ in range(10)]
        with ThreadPoolExecutor(max_workers=5) as pool:
            accepted = list(pool.map(store.reserve, jobs))
        self.assertEqual(sum(accepted), 4)
        a, b, c, d = [job for job, ok in zip(jobs, accepted) if ok]
        store.discard(a)
        store.set_status(b, "running")
        store.finish(c, '{"windows":[]}')
        store.finish(d, None)
        self.assertEqual(store.get(c, include_result=True)["result"], '{"windows":[]}')
        self.assertEqual(store.get(d)["error"], "capture_analysis_failed")
        self.assertTrue(store.reserve(a))
        store.initialize()
        self.assertIsNone(store.get(a))
        self.assertIsNone(store.get(c))
        self.assertEqual(store.get(b)["error"], "analysis_interrupted")
        self.assertEqual(store.get(d)["status"], "failed")


class SQLiteTest(StoreChecks, unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.store = AnalysisStore(Path(folder) / "state.sqlite3", 4, 2)


@unittest.skipUnless(os.getenv("IOT_TEST_POSTGRES_DSN"), "Requires an isolated PostgreSQL test database")
class PostgresTest(StoreChecks, unittest.TestCase):
    def setUp(self):
        import psycopg
        from psycopg import sql
        from psycopg.conninfo import make_conninfo

        url = os.environ["IOT_TEST_POSTGRES_DSN"]
        connection = self.enterContext(psycopg.connect(url, autocommit=True))
        schema = "test_" + uuid4().hex
        identifier = sql.Identifier(schema)
        connection.execute(sql.SQL("CREATE SCHEMA {}").format(identifier))
        self.addCleanup(connection.execute, sql.SQL("DROP SCHEMA {} CASCADE").format(identifier))
        self.dsn = make_conninfo(url, options=f"-c search_path={schema}")
        self.store = PostgresStore(self.dsn, 4, 2)

    def test_application_reopens_saved_result(self):
        with patch.dict(os.environ, IOT_POSTGRES_DSN=self.dsn, IOT_ANALYSIS_DB=""):
            with TestClient(create_app(token="test", analyze=lambda path: '{"windows":[]}')) as client:
                self.assertIsInstance(client.app.state.store, PostgresStore)
                response = client.post("/analyses", content=bytes.fromhex("d4c3b2a1"),
                                       headers={"Authorization": "Bearer test", "X-Capture-Name": "test.pcap",
                                                "Content-Type": "application/octet-stream"})
                self.assertEqual(response.status_code, 202)
                url = response.headers["Location"] + "/result"
            with TestClient(create_app(token="test")) as client:
                self.assertEqual(client.get(url).status_code, 401)
                self.assertEqual(client.get(url, headers={"Authorization": "Bearer test"}).json(), {"windows": []})
