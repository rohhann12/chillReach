"""
Form Filler API - REST endpoints for browser-based form filling.

Endpoints:
Auth:
- POST /auth/signup - Create new user account
- POST /auth/login - Login and get token

Profile:
- POST /users/{user_id}/profile - Submit user data and trigger vectorization
- GET /users/{user_id}/profile - Get user profile

Form Filling:
- POST /fill-form - Submit form filling job (async)
- GET /jobs/{job_id} - Check job status
- GET /jobs - List all jobs

Run: uvicorn form_filler_poc.api:app --port 8001
"""

import os
import uuid
import json
import asyncio
import logging
import hashlib
import secrets
import sqlite3
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from enum import Enum
from contextlib import contextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, EmailStr
from dotenv import load_dotenv

# Load environment
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Form Filler API",
    description="Automated form filling with AI-powered browser automation",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer(auto_error=False)


# ============ Database Setup ============

DB_PATH = Path(__file__).parent / "data" / "app.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


@contextmanager
def get_db():
    """Get database connection."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    """Initialize database tables."""
    with get_db() as conn:
        # Users table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                is_active INTEGER DEFAULT 1
            )
        """)
        # Auth tokens table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS auth_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                token TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)
        # Jobs table (use existing from job_tracker or create here)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT UNIQUE NOT NULL,
                user_id TEXT NOT NULL,
                form_url TEXT NOT NULL,
                company TEXT,
                job_title TEXT,
                batch_id TEXT,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                started_at TIMESTAMP,
                completed_at TIMESTAMP,
                error_message TEXT,
                confirmation_detected INTEGER DEFAULT 0,
                steps_completed INTEGER DEFAULT 0,
                fields_filled TEXT,
                metadata TEXT,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        # Migrate existing jobs table if needed (add new columns)
        try:
            conn.execute("ALTER TABLE jobs ADD COLUMN company TEXT")
        except sqlite3.OperationalError:
            pass  # Column already exists
        try:
            conn.execute("ALTER TABLE jobs ADD COLUMN job_title TEXT")
        except sqlite3.OperationalError:
            pass
        try:
            conn.execute("ALTER TABLE jobs ADD COLUMN batch_id TEXT")
        except sqlite3.OperationalError:
            pass

        conn.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tokens_token ON auth_tokens(token)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_user ON jobs(user_id)")
        try:
            conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_batch ON jobs(batch_id)")
        except sqlite3.OperationalError:
            pass
        conn.commit()
    logger.info(f"Database initialized: {DB_PATH}")


# Initialize DB on startup
init_db()


# ============ Pydantic Models ============

class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    PARTIAL = "partial"


class SignupRequest(BaseModel):
    """User signup request."""
    email: str
    password: str
    full_name: Optional[str] = None


class LoginRequest(BaseModel):
    """User login request."""
    email: str
    password: str


class AuthResponse(BaseModel):
    """Authentication response."""
    user_id: str
    email: str
    token: str
    expires_at: datetime


class SectionedProfileData(BaseModel):
    """Sectioned user profile for vectorization."""
    personal_details: Optional[Dict[str, Any]] = None
    contact: Optional[Dict[str, Any]] = None
    education: Optional[Dict[str, Any]] = None
    work_experience: Optional[Dict[str, Any]] = None
    skills: Optional[Dict[str, Any]] = None
    certifications: Optional[Dict[str, Any]] = None
    projects: Optional[Dict[str, Any]] = None
    documents: Optional[Dict[str, Any]] = None
    disclosures: Optional[Dict[str, Any]] = None
    other: Optional[Dict[str, Any]] = None


class FormFillRequest(BaseModel):
    """Request to fill a form."""
    url: str
    instructions: Optional[str] = None
    headless: bool = True
    max_steps: int = 50


class FormFillResponse(BaseModel):
    """Response for form fill request."""
    job_id: str
    status: JobStatus
    message: str


class JobApplication(BaseModel):
    """Single job application in a batch."""
    url: str
    company: Optional[str] = None
    job_title: Optional[str] = None
    instructions: Optional[str] = None


class BatchApplyRequest(BaseModel):
    """Request to apply to multiple jobs."""
    jobs: List[JobApplication]
    headless: bool = True
    max_steps_per_job: int = 50


class BatchApplyResponse(BaseModel):
    """Response for batch apply request."""
    batch_id: str
    jobs_queued: int
    job_ids: List[str]
    message: str


class JobResult(BaseModel):
    """Result of a form filling job."""
    job_id: str
    status: JobStatus
    user_id: str
    form_url: str
    company: Optional[str] = None
    job_title: Optional[str] = None
    created_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    fields_filled: List[str] = Field(default_factory=list)
    confirmation_detected: bool = False
    error: Optional[str] = None


# ============ Auth Helpers ============

def hash_password(password: str) -> str:
    """Hash a password with salt."""
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return f"{salt}:{hashed.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its hash."""
    try:
        salt, hashed = password_hash.split(':')
        new_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return new_hash.hex() == hashed
    except Exception:
        return False


def generate_token() -> str:
    """Generate a secure auth token."""
    return secrets.token_urlsafe(32)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """Dependency to get current authenticated user."""
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")

    token = credentials.credentials

    with get_db() as conn:
        row = conn.execute(
            """SELECT u.user_id, u.email, u.full_name
               FROM auth_tokens t
               JOIN users u ON t.user_id = u.user_id
               WHERE t.token = ? AND t.expires_at > datetime('now')""",
            (token,)
        ).fetchone()

    if not row:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return dict(row)


# ============ Memory Store ============

_memory_store = None


def get_memory_store():
    global _memory_store
    if _memory_store is None:
        from form_filler_poc.user_memory import UserMemoryStore
        _memory_store = UserMemoryStore(persist_directory="./data/chromadb")
    return _memory_store


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "form-filler", "version": "0.2.0"}


# ============ Auth Endpoints ============

@app.post("/auth/signup", response_model=AuthResponse)
async def signup(request: SignupRequest):
    """Create a new user account."""
    user_id = str(uuid.uuid4())
    password_hash = hash_password(request.password)

    with get_db() as conn:
        # Check if email already exists
        existing = conn.execute(
            "SELECT user_id FROM users WHERE email = ?", (request.email,)
        ).fetchone()

        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")

        # Create user
        conn.execute(
            """INSERT INTO users (user_id, email, password_hash, full_name)
               VALUES (?, ?, ?, ?)""",
            (user_id, request.email, password_hash, request.full_name)
        )

        # Generate token
        token = generate_token()
        expires_at = datetime.utcnow() + timedelta(days=7)

        conn.execute(
            """INSERT INTO auth_tokens (user_id, token, expires_at)
               VALUES (?, ?, ?)""",
            (user_id, token, expires_at.isoformat())
        )
        conn.commit()

    logger.info(f"User signed up: {request.email} -> {user_id}")

    return AuthResponse(
        user_id=user_id,
        email=request.email,
        token=token,
        expires_at=expires_at
    )


@app.post("/auth/login", response_model=AuthResponse)
async def login(request: LoginRequest):
    """Login and get auth token."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT user_id, email, password_hash FROM users WHERE email = ?",
            (request.email,)
        ).fetchone()

        if not row or not verify_password(request.password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid email or password")

        user_id = row["user_id"]

        # Generate new token
        token = generate_token()
        expires_at = datetime.utcnow() + timedelta(days=7)

        conn.execute(
            """INSERT INTO auth_tokens (user_id, token, expires_at)
               VALUES (?, ?, ?)""",
            (user_id, token, expires_at.isoformat())
        )

        # Update last login
        conn.execute(
            "UPDATE users SET last_login = ? WHERE user_id = ?",
            (datetime.utcnow().isoformat(), user_id)
        )
        conn.commit()

    logger.info(f"User logged in: {request.email}")

    return AuthResponse(
        user_id=user_id,
        email=request.email,
        token=token,
        expires_at=expires_at
    )


@app.get("/auth/me")
async def get_current_user_info(user: Dict = Depends(get_current_user)):
    """Get current user info."""
    return user


# ============ Profile Endpoints ============

@app.post("/profile")
async def submit_profile(
    profile: SectionedProfileData,
    background_tasks: BackgroundTasks,
    user: Dict = Depends(get_current_user)
):
    """
    Submit user profile data and trigger vectorization.

    The profile is organized by sections (personal_details, education, work_experience, etc.)
    and will be vectorized for semantic search during form filling.
    """
    user_id = user["user_id"]
    memory = get_memory_store()

    # Convert to dict, removing None sections
    profile_dict = profile.model_dump(exclude_none=True)

    # Count fields
    total_fields = sum(len(section) for section in profile_dict.values())

    if total_fields == 0:
        raise HTTPException(status_code=400, detail="No profile data provided")

    # Store in vector DB (this triggers vectorization)
    memory.add_sectioned_profile(user_id, profile_dict)

    sections_stored = list(profile_dict.keys())

    logger.info(f"Profile vectorized for user {user_id}: {total_fields} fields in {len(sections_stored)} sections")

    return {
        "success": True,
        "user_id": user_id,
        "sections_stored": sections_stored,
        "total_fields": total_fields,
        "message": "Profile data vectorized successfully"
    }


@app.get("/profile")
async def get_profile(user: Dict = Depends(get_current_user)):
    """Get current user's profile data."""
    user_id = user["user_id"]
    memory = get_memory_store()

    # Get all data organized by section
    all_data = memory.get_all_user_data(user_id)

    if not all_data or all(not v for v in all_data.values()):
        raise HTTPException(status_code=404, detail="No profile data found")

    return {
        "user_id": user_id,
        "profile": all_data,
        "sections": list(all_data.keys())
    }


@app.delete("/profile")
async def delete_profile(user: Dict = Depends(get_current_user)):
    """Delete current user's profile data."""
    user_id = user["user_id"]
    memory = get_memory_store()
    memory.clear_user_data(user_id)
    return {"success": True, "message": "Profile deleted"}


# ============ Form Filling Endpoints ============

@app.post("/fill-form", response_model=FormFillResponse)
async def submit_form_fill(
    request: FormFillRequest,
    background_tasks: BackgroundTasks,
    user: Dict = Depends(get_current_user)
):
    """
    Submit a single form filling job.

    The agent will navigate to the URL and fill the form using the user's
    vectorized profile data. The job runs in the background.
    """
    user_id = user["user_id"]
    job_id = str(uuid.uuid4())

    # Store job in SQLite
    with get_db() as conn:
        conn.execute(
            """INSERT INTO jobs (job_id, user_id, form_url, status)
               VALUES (?, ?, ?, ?)""",
            (job_id, user_id, request.url, JobStatus.PENDING.value)
        )
        conn.commit()

    # Queue the background task
    background_tasks.add_task(
        run_form_fill_job, job_id, user_id, request
    )

    logger.info(f"Form fill job queued: {job_id} for user {user_id}")

    return FormFillResponse(
        job_id=job_id,
        status=JobStatus.PENDING,
        message=f"Job queued. Poll GET /jobs/{job_id} for status."
    )


@app.post("/apply-batch", response_model=BatchApplyResponse)
async def submit_batch_apply(
    request: BatchApplyRequest,
    background_tasks: BackgroundTasks,
    user: Dict = Depends(get_current_user)
):
    """
    Submit multiple job applications as a batch.

    Each job in the batch will be queued and processed sequentially.
    The agent runs browser-use in headless mode for each application.

    Example request:
    ```json
    {
        "jobs": [
            {"url": "https://company1.com/apply", "company": "Google", "job_title": "SWE"},
            {"url": "https://company2.com/apply", "company": "Meta", "job_title": "Backend Eng"}
        ],
        "headless": true,
        "max_steps_per_job": 50
    }
    ```
    """
    user_id = user["user_id"]
    batch_id = str(uuid.uuid4())
    job_ids = []

    # Create all jobs in the batch
    with get_db() as conn:
        for job_app in request.jobs:
            job_id = str(uuid.uuid4())
            job_ids.append(job_id)

            conn.execute(
                """INSERT INTO jobs (job_id, user_id, form_url, company, job_title, batch_id, status, metadata)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    job_id,
                    user_id,
                    job_app.url,
                    job_app.company,
                    job_app.job_title,
                    batch_id,
                    JobStatus.PENDING.value,
                    json.dumps({
                        "instructions": job_app.instructions,
                        "headless": request.headless,
                        "max_steps": request.max_steps_per_job
                    })
                )
            )
        conn.commit()

    # Queue the batch processing task
    background_tasks.add_task(
        run_batch_jobs, batch_id, user_id, job_ids, request.headless, request.max_steps_per_job
    )

    logger.info(f"Batch {batch_id} queued: {len(job_ids)} jobs for user {user_id}")

    return BatchApplyResponse(
        batch_id=batch_id,
        jobs_queued=len(job_ids),
        job_ids=job_ids,
        message=f"Batch queued. Poll GET /batch/{batch_id} for status."
    )


@app.get("/batch/{batch_id}")
async def get_batch_status(batch_id: str, user: Dict = Depends(get_current_user)):
    """Get status of all jobs in a batch."""
    user_id = user["user_id"]

    with get_db() as conn:
        rows = conn.execute(
            """SELECT job_id, form_url, company, job_title, status,
                      created_at, completed_at, confirmation_detected, error_message
               FROM jobs
               WHERE batch_id = ? AND user_id = ?
               ORDER BY created_at ASC""",
            (batch_id, user_id)
        ).fetchall()

    if not rows:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} not found")

    jobs = []
    completed = 0
    succeeded = 0
    failed = 0

    for row in rows:
        status = row["status"]
        if status in ("success", "failed", "partial"):
            completed += 1
        if status == "success":
            succeeded += 1
        if status == "failed":
            failed += 1

        jobs.append({
            "job_id": row["job_id"],
            "form_url": row["form_url"],
            "company": row["company"],
            "job_title": row["job_title"],
            "status": row["status"],
            "created_at": row["created_at"],
            "completed_at": row["completed_at"],
            "success": row["status"] == "success" and row["confirmation_detected"],
            "error": row["error_message"]
        })

    total = len(jobs)
    batch_status = "pending"
    if completed == total:
        batch_status = "completed"
    elif completed > 0:
        batch_status = "running"

    return {
        "batch_id": batch_id,
        "status": batch_status,
        "total": total,
        "completed": completed,
        "succeeded": succeeded,
        "failed": failed,
        "pending": total - completed,
        "jobs": jobs
    }


@app.get("/jobs/{job_id}")
async def get_job_status(job_id: str, user: Dict = Depends(get_current_user)):
    """Get the status of a form filling job."""
    user_id = user["user_id"]

    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM jobs WHERE job_id = ? AND user_id = ?",
            (job_id, user_id)
        ).fetchone()

    if not row:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    job = dict(row)

    # Parse fields_filled JSON
    fields_filled = []
    if job.get("fields_filled"):
        import json
        try:
            fields_filled = json.loads(job["fields_filled"])
        except Exception:
            fields_filled = []

    return JobResult(
        job_id=job["job_id"],
        status=JobStatus(job["status"]),
        user_id=job["user_id"],
        form_url=job["form_url"],
        created_at=job.get("created_at"),
        started_at=job.get("started_at"),
        completed_at=job.get("completed_at"),
        fields_filled=fields_filled,
        confirmation_detected=bool(job.get("confirmation_detected")),
        error=job.get("error_message")
    )


@app.get("/jobs")
async def list_jobs(
    limit: int = 20,
    user: Dict = Depends(get_current_user)
):
    """List user's form filling jobs."""
    user_id = user["user_id"]

    with get_db() as conn:
        rows = conn.execute(
            """SELECT job_id, form_url, status, created_at, completed_at,
                      confirmation_detected, error_message
               FROM jobs
               WHERE user_id = ?
               ORDER BY created_at DESC
               LIMIT ?""",
            (user_id, limit)
        ).fetchall()

    jobs = []
    for row in rows:
        jobs.append({
            "job_id": row["job_id"],
            "form_url": row["form_url"],
            "status": row["status"],
            "created_at": row["created_at"],
            "completed_at": row["completed_at"],
            "success": row["status"] == "success" and row["confirmation_detected"],
            "error": row["error_message"]
        })

    return {"jobs": jobs, "count": len(jobs)}


# ============ Background Tasks ============

async def run_form_fill_job(job_id: str, user_id: str, request: FormFillRequest):
    """Background task to run form filling using IntegratedFormFiller."""
    # Update status to running
    with get_db() as conn:
        conn.execute(
            "UPDATE jobs SET status = ?, started_at = ? WHERE job_id = ?",
            (JobStatus.RUNNING.value, datetime.utcnow().isoformat(), job_id)
        )
        conn.commit()

    try:
        from form_filler_poc.integrated_form_filler import IntegratedFormFiller

        # Create filler
        filler = IntegratedFormFiller(user_id=user_id)

        # Run form filling
        result = await filler.fill_form(
            url=request.url,
            max_steps=request.max_steps,
            headless=request.headless
        )

        # Determine final status
        if result.get("success"):
            status = JobStatus.SUCCESS
        elif result.get("form_submitted"):
            status = JobStatus.PARTIAL
        else:
            status = JobStatus.FAILED

        # Update job
        with get_db() as conn:
            conn.execute(
                """UPDATE jobs SET
                   status = ?,
                   completed_at = ?,
                   confirmation_detected = ?,
                   steps_completed = ?,
                   fields_filled = ?,
                   error_message = ?
                   WHERE job_id = ?""",
                (
                    status.value,
                    datetime.utcnow().isoformat(),
                    1 if result.get("success") else 0,
                    result.get("steps", 0),
                    json.dumps(result.get("filled_fields", [])),
                    result.get("error"),
                    job_id
                )
            )
            conn.commit()

        logger.info(f"Job {job_id} completed: {status.value}")

    except Exception as e:
        logger.exception(f"Job {job_id} failed: {e}")
        with get_db() as conn:
            conn.execute(
                """UPDATE jobs SET
                   status = ?,
                   completed_at = ?,
                   error_message = ?
                   WHERE job_id = ?""",
                (
                    JobStatus.FAILED.value,
                    datetime.utcnow().isoformat(),
                    str(e),
                    job_id
                )
            )
            conn.commit()


async def run_batch_jobs(
    batch_id: str,
    user_id: str,
    job_ids: List[str],
    headless: bool,
    max_steps: int
):
    """
    Background task to process all jobs in a batch sequentially.

    Runs each job one at a time using browser-use in headless mode.
    """
    from form_filler_poc.integrated_form_filler import IntegratedFormFiller

    logger.info(f"Starting batch {batch_id}: {len(job_ids)} jobs")

    for job_id in job_ids:
        # Get job details from DB
        with get_db() as conn:
            row = conn.execute(
                "SELECT form_url, metadata FROM jobs WHERE job_id = ?",
                (job_id,)
            ).fetchone()

        if not row:
            logger.error(f"Job {job_id} not found in batch {batch_id}")
            continue

        form_url = row["form_url"]
        metadata = json.loads(row["metadata"] or "{}")
        job_max_steps = metadata.get("max_steps", max_steps)

        # Update status to running
        with get_db() as conn:
            conn.execute(
                "UPDATE jobs SET status = ?, started_at = ? WHERE job_id = ?",
                (JobStatus.RUNNING.value, datetime.utcnow().isoformat(), job_id)
            )
            conn.commit()

        logger.info(f"Batch {batch_id}: Starting job {job_id} - {form_url}")

        try:
            # Create filler for this job
            filler = IntegratedFormFiller(user_id=user_id)

            # Run form filling
            result = await filler.fill_form(
                url=form_url,
                max_steps=job_max_steps,
                headless=headless
            )

            # Determine final status
            if result.get("success"):
                status = JobStatus.SUCCESS
            elif result.get("form_submitted"):
                status = JobStatus.PARTIAL
            else:
                status = JobStatus.FAILED

            # Update job
            with get_db() as conn:
                conn.execute(
                    """UPDATE jobs SET
                       status = ?,
                       completed_at = ?,
                       confirmation_detected = ?,
                       steps_completed = ?,
                       fields_filled = ?,
                       error_message = ?
                       WHERE job_id = ?""",
                    (
                        status.value,
                        datetime.utcnow().isoformat(),
                        1 if result.get("success") else 0,
                        result.get("steps", 0),
                        json.dumps(result.get("filled_fields", [])),
                        result.get("error"),
                        job_id
                    )
                )
                conn.commit()

            logger.info(f"Batch {batch_id}: Job {job_id} completed - {status.value}")

        except Exception as e:
            logger.exception(f"Batch {batch_id}: Job {job_id} failed - {e}")
            with get_db() as conn:
                conn.execute(
                    """UPDATE jobs SET
                       status = ?,
                       completed_at = ?,
                       error_message = ?
                       WHERE job_id = ?""",
                    (
                        JobStatus.FAILED.value,
                        datetime.utcnow().isoformat(),
                        str(e),
                        job_id
                    )
                )
                conn.commit()

        # Small delay between jobs to avoid rate limiting
        await asyncio.sleep(2)

    logger.info(f"Batch {batch_id} completed: {len(job_ids)} jobs processed")


# ============ CLI Entry Point ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

