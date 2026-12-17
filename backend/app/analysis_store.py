import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from time import time_ns


class AnalysisStore:
    def __init__(self, path: Path | str, max_pending: int, max_results: int):
        self.path = path
        self.max_pending = max_pending
        self.max_results = max_results

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            yield db

    def execute(self, db, statement, parameters=()):
        return db.execute(statement, parameters)

    def lock_queue(self, db):
        db.execute("BEGIN IMMEDIATE")

    def initialize(self):
        if isinstance(self.path, Path):
            self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS analyses (
                    id TEXT PRIMARY KEY, status TEXT NOT NULL,
                    result TEXT, error TEXT, finished_at BIGINT
                )
            """)
            db.execute("DELETE FROM analyses WHERE status = 'uploading'")
            self.execute(db, """
                UPDATE analyses SET status = 'failed', error = 'analysis_interrupted', finished_at = ?
                WHERE status IN ('queued', 'running')
            """, (time_ns(),))
            self.prune(db)

    def reserve(self, job_id):
        with self.connect() as db:
            self.lock_queue(db)
            pending = db.execute("SELECT COUNT(*) AS pending FROM analyses WHERE finished_at IS NULL").fetchone()
            if pending["pending"] >= self.max_pending:
                return False
            self.execute(db, "INSERT INTO analyses (id, status) VALUES (?, 'uploading')", (str(job_id),))
            return True

    def set_status(self, job_id, status):
        with self.connect() as db:
            self.execute(db, "UPDATE analyses SET status = ? WHERE id = ?", (status, str(job_id)))

    def discard(self, job_id):
        with self.connect() as db:
            self.execute(db, "DELETE FROM analyses WHERE id = ?", (str(job_id),))

    def finish(self, job_id, result):
        status = "completed" if result is not None else "failed"
        error = "capture_analysis_failed" if result is None else None
        with self.connect() as db:
            self.lock_queue(db)
            self.execute(db, """
                UPDATE analyses SET status = ?, result = ?, error = ?, finished_at = ? WHERE id = ?
            """, (status, result, error, time_ns(), str(job_id)))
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


class PostgresStore(AnalysisStore):
    @contextmanager
    def connect(self):
        import psycopg
        from psycopg.rows import dict_row

        with psycopg.connect(self.path, row_factory=dict_row, connect_timeout=5) as db:
            yield db

    def execute(self, db, statement, parameters=()):
        return db.execute(statement.replace("?", "%s"), parameters)

    def lock_queue(self, db):
        db.execute("LOCK TABLE analyses IN SHARE ROW EXCLUSIVE MODE")
