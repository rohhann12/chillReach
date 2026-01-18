"""
Job Tracker - SQLite-based job queue and status tracking for form filling.

Tracks:
- Job status: pending, running, success, failed
- User who submitted the job
- Form URL being filled
- Timestamps (created, started, completed)
- Error messages if failed
- Success confirmation (thank you screen detected)
"""

import sqlite3
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from enum import Enum
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    PARTIAL = "partial"  # Form filled but no confirmation detected


class JobTracker:
    """SQLite-based job queue and status tracker."""

    def __init__(self, db_path: str = "data/jobs.db"):
        """Initialize the job tracker with SQLite database."""
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        logger.info(f"JobTracker initialized: {self.db_path}")

    def _init_db(self):
        """Create tables if they don't exist."""
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id TEXT UNIQUE NOT NULL,
                    user_id TEXT NOT NULL,
                    form_url TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    started_at TIMESTAMP,
                    completed_at TIMESTAMP,
                    error_message TEXT,
                    confirmation_detected INTEGER DEFAULT 0,
                    steps_completed INTEGER DEFAULT 0,
                    metadata TEXT,
                    logs TEXT
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_status ON jobs(status)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_user ON jobs(user_id)")
            conn.commit()

    @contextmanager
    def _get_conn(self):
        """Get a database connection."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def create_job(
        self,
        job_id: str,
        user_id: str,
        form_url: str,
        metadata: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Create a new job in the queue."""
        with self._get_conn() as conn:
            conn.execute(
                """INSERT INTO jobs (job_id, user_id, form_url, metadata)
                   VALUES (?, ?, ?, ?)""",
                (job_id, user_id, form_url, json.dumps(metadata or {}))
            )
            conn.commit()
        logger.info(f"Job created: {job_id} for user {user_id}")
        return self.get_job(job_id)

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get a job by ID."""
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM jobs WHERE job_id = ?", (job_id,)
            ).fetchone()
            return dict(row) if row else None

    def update_status(
        self,
        job_id: str,
        status: JobStatus,
        error_message: Optional[str] = None,
        confirmation_detected: bool = False,
        steps_completed: int = 0
    ):
        """Update job status."""
        now = datetime.utcnow().isoformat()
        updates = {"status": status.value}
        
        if status == JobStatus.RUNNING:
            updates["started_at"] = now
        elif status in (JobStatus.SUCCESS, JobStatus.FAILED, JobStatus.PARTIAL):
            updates["completed_at"] = now
            updates["confirmation_detected"] = 1 if confirmation_detected else 0
            updates["steps_completed"] = steps_completed
            if error_message:
                updates["error_message"] = error_message

        set_clause = ", ".join(f"{k} = ?" for k in updates.keys())
        values = list(updates.values()) + [job_id]
        
        with self._get_conn() as conn:
            conn.execute(f"UPDATE jobs SET {set_clause} WHERE job_id = ?", values)
            conn.commit()
        
        logger.info(f"Job {job_id} -> {status.value}")

    def append_log(self, job_id: str, log_entry: str):
        """Append a log entry to the job."""
        timestamp = datetime.utcnow().isoformat()
        entry = f"[{timestamp}] {log_entry}\n"
        
        with self._get_conn() as conn:
            conn.execute(
                "UPDATE jobs SET logs = COALESCE(logs, '') || ? WHERE job_id = ?",
                (entry, job_id)
            )
            conn.commit()

    def get_pending_jobs(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get pending jobs to process."""
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM jobs WHERE status = 'pending' ORDER BY created_at LIMIT ?",
                (limit,)
            ).fetchall()
            return [dict(row) for row in rows]

    def get_jobs_by_user(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all jobs for a user."""
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM jobs WHERE user_id = ? ORDER BY created_at DESC",
                (user_id,)
            ).fetchall()
            return [dict(row) for row in rows]

    def get_stats(self) -> Dict[str, int]:
        """Get job statistics."""
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT status, COUNT(*) as count FROM jobs GROUP BY status"
            ).fetchall()
            return {row["status"]: row["count"] for row in rows}

