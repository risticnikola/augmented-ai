import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


class JobStatus:
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class JobStorage:
    """
    Tracks background agent jobs in a dedicated SQLite table.
    Thread-safe — each call opens its own connection with WAL mode.
    """

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id          TEXT PRIMARY KEY,
                    status      TEXT NOT NULL DEFAULT 'running',
                    prompt      TEXT,
                    result      TEXT,
                    error       TEXT,
                    created_at  TEXT NOT NULL,
                    finished_at TEXT
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS jobs_created ON jobs (created_at DESC)")

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path, check_same_thread=False)

    def create(self, job_id: str, prompt: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO jobs (id, status, prompt, created_at) VALUES (?, ?, ?, ?)",
                (job_id, JobStatus.RUNNING, prompt, _now()),
            )

    def complete(self, job_id: str, result: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE jobs SET status=?, result=?, finished_at=? WHERE id=?",
                (JobStatus.DONE, result, _now(), job_id),
            )

    def fail(self, job_id: str, error: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE jobs SET status=?, error=?, finished_at=? WHERE id=?",
                (JobStatus.FAILED, error[:2000], _now(), job_id),
            )

    def get(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT id, status, prompt, result, error, created_at, finished_at "
                "FROM jobs WHERE id=?",
                (job_id,),
            ).fetchone()
        return _row(row) if row else None

    def list_recent(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, status, prompt, result, error, created_at, finished_at "
                "FROM jobs ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [_row(r) for r in rows]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row(row: tuple) -> Dict[str, Any]:
    return {
        "job_id": row[0],
        "status": row[1],
        "prompt": row[2],
        "result": row[3],
        "error": row[4],
        "created_at": row[5],
        "finished_at": row[6],
    }
