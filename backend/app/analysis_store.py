import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from time import time_ns

from .observations import observations

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


class AnalysisStore:
    def __init__(self, path: Path | str, max_pending: int, max_results: int):
        self.path = path
        self.max_pending = max_pending
        self.max_results = max_results

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            yield db

    def parameters(self, statement):
        return statement

    def execute(self, db, statement, parameters=()):
        return db.execute(self.parameters(statement), parameters)

    def lock_queue(self, db):
        db.execute("BEGIN IMMEDIATE")

    def ensure_columns(self, db):
        columns = {row["name"] for row in db.execute("PRAGMA table_info(analyses)")}
        if "capture_name" not in columns:
            db.execute("ALTER TABLE analyses ADD COLUMN capture_name TEXT")

    def initialize(self):
        if isinstance(self.path, Path):
            self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS analyses (
                    id TEXT PRIMARY KEY, status TEXT NOT NULL,
                    result TEXT, error TEXT, finished_at BIGINT,
                    capture_name TEXT
                )
            """)
            self.ensure_columns(db)
            db.execute("""
                CREATE TABLE IF NOT EXISTS analysis_devices (
                    analysis_id TEXT NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
                    mac TEXT NOT NULL, first_utc TEXT NOT NULL, last_utc TEXT NOT NULL,
                    known INTEGER NOT NULL, unknown INTEGER NOT NULL, unscored INTEGER NOT NULL,
                    latest_utc TEXT, latest_status TEXT, confidence DOUBLE PRECISION,
                    last_known_label TEXT, last_known_utc TEXT,
                    PRIMARY KEY (analysis_id, mac)
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS analysis_alerts (
                    analysis_id TEXT NOT NULL, mac TEXT NOT NULL, window_start_utc TEXT NOT NULL,
                    confidence DOUBLE PRECISION NOT NULL, threshold DOUBLE PRECISION NOT NULL,
                    candidate TEXT NOT NULL, reason TEXT NOT NULL,
                    PRIMARY KEY (analysis_id, mac, window_start_utc),
                    FOREIGN KEY (analysis_id, mac) REFERENCES analysis_devices(analysis_id, mac)
                        ON DELETE CASCADE
                )
            """)
            db.execute("DELETE FROM analyses WHERE status = 'uploading'")
            self.execute(db, """
                UPDATE analyses SET status = 'failed', error = 'analysis_interrupted', finished_at = ?
                WHERE status IN ('queued', 'running')
            """, (time_ns(),))
            self.prune(db)
            # Backfill pre-inventory results without reading a capture or loading a model.
            for row in db.execute("""
                SELECT id, result FROM analyses a WHERE status = 'completed'
                AND NOT EXISTS (SELECT 1 FROM analysis_devices d WHERE d.analysis_id = a.id)
            """):
                self.save_observations(db, row["id"], observations(row["result"]))

    def save_observations(self, db, job_id, records):
        devices, alerts = records
        with closing(db.cursor()) as cursor:
            cursor.executemany(self.parameters("""
                INSERT INTO analysis_devices
                    (analysis_id, mac, first_utc, last_utc, known, unknown, unscored,
                     latest_utc, latest_status, confidence, last_known_label, last_known_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """), ((job_id, d["mac"], d["first_utc"], d["last_utc"], d["known"], d["unknown"],
                    d["unscored"], d["latest_utc"], d["latest_status"], d["confidence"],
                    d["last_known_label"], d["last_known_utc"]) for d in devices))
            cursor.executemany(self.parameters("""
                INSERT INTO analysis_alerts
                    (analysis_id, mac, window_start_utc, confidence, threshold, candidate, reason)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """), ((job_id, *alert) for alert in alerts))

    def reserve(self, job_id, capture_name=None):
        with self.connect() as db:
            self.lock_queue(db)
            pending = db.execute("SELECT COUNT(*) AS pending FROM analyses WHERE finished_at IS NULL").fetchone()
            if pending["pending"] >= self.max_pending:
                return False
            self.execute(db, "INSERT INTO analyses (id, status, capture_name) VALUES (?, 'uploading', ?)",
                         (str(job_id), capture_name))
            return True

    def set_status(self, job_id, status):
        with self.connect() as db:
            self.execute(db, "UPDATE analyses SET status = ? WHERE id = ?", (status, str(job_id)))

    def discard(self, job_id):
        with self.connect() as db:
            self.execute(db, "DELETE FROM analyses WHERE id = ?", (str(job_id),))

    def finish(self, job_id, result):
        records = observations(result) if result is not None else None
        status = "completed" if result is not None else "failed"
        error = "capture_analysis_failed" if result is None else None
        with self.connect() as db:
            self.lock_queue(db)
            changed = self.execute(db, """
                UPDATE analyses SET status = ?, result = ?, error = ?, finished_at = ?
                WHERE id = ? AND finished_at IS NULL
            """, (status, result, error, time_ns(), str(job_id)))
            if changed.rowcount and records is not None:
                self.save_observations(db, str(job_id), records)
            self.prune(db)

    def prune(self, db):
        self.execute(db, """
            DELETE FROM analyses WHERE finished_at IS NOT NULL AND id NOT IN (
                SELECT id FROM analyses WHERE finished_at IS NOT NULL
                ORDER BY finished_at DESC, id DESC LIMIT ?
            )
        """, (self.max_results,))

    def get(self, job_id, *, include_result=False):
        columns = "status, error, result" if include_result else "status, error"
        with self.connect() as db:
            return self.execute(db, f"SELECT {columns} FROM analyses WHERE id = ? AND status != 'uploading'",
                                (str(job_id),)).fetchone()

    def devices(self, job_id):
        with self.connect() as db:
            rows = self.execute(db, """
                SELECT * FROM analysis_devices WHERE analysis_id = ? ORDER BY mac
            """, (str(job_id),))
            return [dict(row) for row in rows]

    def alerts(self, job_id, mac=None):
        query = "SELECT * FROM analysis_alerts WHERE analysis_id = ?"
        params = [str(job_id)]
        if mac is not None:
            query += " AND mac = ?"
            params.append(mac.lower())
        with self.connect() as db:
            rows = self.execute(db, query + " ORDER BY window_start_utc DESC, mac", params)
            return [dict(row) for row in rows]

    def list_recent(self):
        with self.connect() as db:
            rows = db.execute("""
                SELECT a.id, a.status, a.capture_name, a.error, a.finished_at,
                       (SELECT COUNT(*) FROM analysis_devices d WHERE d.analysis_id = a.id) AS device_count,
                       (SELECT COUNT(*) FROM analysis_alerts al WHERE al.analysis_id = a.id) AS alert_count
                FROM analyses a
                WHERE a.status != 'uploading'
                ORDER BY CASE WHEN a.finished_at IS NULL THEN 0 ELSE 1 END, a.finished_at DESC, a.id DESC
            """)
            return [{
                "id": row["id"],
                "status": row["status"],
                "capture_name": row["capture_name"],
                "error": row["error"],
                "finished_at_utc": (
                    (EPOCH + timedelta(seconds=row["finished_at"] // 1_000_000_000)).isoformat()
                    if row["finished_at"] is not None else None
                ),
                "device_count": row["device_count"],
                "alert_count": row["alert_count"],
            } for row in rows]


class PostgresStore(AnalysisStore):
    @contextmanager
    def connect(self):
        import psycopg
        from psycopg.rows import dict_row

        with psycopg.connect(self.path, row_factory=dict_row, connect_timeout=5) as db:
            yield db

    def parameters(self, statement):
        return statement.replace("?", "%s")

    def lock_queue(self, db):
        db.execute("LOCK TABLE analyses IN SHARE ROW EXCLUSIVE MODE")

    def ensure_columns(self, db):
        db.execute("ALTER TABLE analyses ADD COLUMN IF NOT EXISTS capture_name TEXT")
