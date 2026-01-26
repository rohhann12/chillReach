"""
Form Filler API - REST endpoints for browser-based form filling.

Authentication:
- Supports both Bearer tokens (Authorization header) and HTTP-only cookies
- Middleware automatically checks for auth_token in cookies
- All authenticated endpoints work with either method

Endpoints:
Auth:
- POST /auth/signup - Create new user account (sets auth cookie)
- POST /auth/login - Login and get token (sets auth cookie)
- POST /auth/logout - Logout and clear auth cookie
- GET /auth/me - Get current user info

Profile:
- POST /users/{user_id}/profile - Submit user data and trigger vectorization
- GET /users/{user_id}/profile - Get user profile

Form Filling:
- POST /fill-form - Submit form filling job (async)
- GET /jobs/{job_id} - Check job status
- GET /jobs - List all jobs

Jobs Data (optional auth via cookie or Bearer token):
- GET /api/jobs - Get jobs with pagination and filtering
- GET /api/jobs/{job_id} - Get specific job by ID

User Selected Jobs (requires auth):
- POST /api/users/selected-jobs - Save selected jobs for user (requires auth)
- GET /api/users/selected-jobs - Get user's selected jobs (requires auth)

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

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends, Header, Request, Response
from form_filler_poc.job_queue.redis_queue import get_redis_queue
from form_filler_poc.job_queue.job_worker import JobApplicationWorker
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, EmailStr
from starlette.middleware.base import BaseHTTPMiddleware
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


# ============ Background Worker Lifecycle ============

# Global worker task reference
_worker_task = None
_worker_instance = None


@app.on_event("startup")
async def startup_event():
    """Start the background worker on application startup."""
    global _worker_task, _worker_instance

    try:
        redis_queue = get_redis_queue()
        await redis_queue.connect()

        _worker_instance = JobApplicationWorker(redis_queue)
        _worker_task = asyncio.create_task(_worker_instance.start())

        logger.info("=" * 60)
        logger.info("[API] 🚀 BACKGROUND WORKER STARTED")
        logger.info("[API]    Redis Queue: Connected")
        logger.info("[API]    Worker: Running")
        logger.info("[API]    Max Concurrent Jobs: 3")
        logger.info("=" * 60)
    except Exception as e:
        logger.error(f"[API] ❌ Failed to start background worker: {e}")
        logger.exception(e)


@app.on_event("shutdown")
async def shutdown_event():
    """Stop the background worker on application shutdown."""
    global _worker_task, _worker_instance

    logger.info("[API] 🛑 Shutting down background worker...")

    if _worker_instance:
        _worker_instance.stop()

    if _worker_task:
        _worker_task.cancel()
        try:
            await _worker_task
        except asyncio.CancelledError:
            pass

    # Disconnect Redis
    redis_queue = get_redis_queue()
    await redis_queue.disconnect()

    logger.info("[API] ✅ Background worker stopped")


# ============ Cookie Auth Middleware ============

class CookieAuthMiddleware(BaseHTTPMiddleware):
    """
    Middleware to check for auth_token in cookies and add it to request state.
    This allows endpoints to authenticate users via cookies instead of just Bearer tokens.
    """

    async def dispatch(self, request: Request, call_next):
        # Check if auth_token exists in cookies
        auth_token = request.cookies.get("auth_token")

        if auth_token:
            # Store token in request state for use by dependencies
            request.state.cookie_auth_token = auth_token
            logger.debug(f"Found auth_token in cookie for {request.url.path}")

        response = await call_next(request)
        return response


app.add_middleware(CookieAuthMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,  # Allow cookies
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
        # Form filling jobs table (renamed to avoid conflict with job listings table)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS form_filling_jobs (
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

        # User profiles table - stores all profile data for persistence
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT UNIQUE NOT NULL,

                -- Personal Details
                first_name TEXT,
                last_name TEXT,
                gender TEXT,
                citizenship TEXT,

                -- Contact Information
                email TEXT,
                phone TEXT,
                address TEXT,
                city TEXT,
                state TEXT,
                zip_code TEXT,
                country TEXT,
                linkedin TEXT,
                twitter TEXT,
                github TEXT,
                portfolio TEXT,
                other_url TEXT,

                -- Job Preferences
                current_salary TEXT,
                expected_salary TEXT,
                notice_period TEXT,
                total_experience TEXT,
                expected_joining_date TEXT,
                companies_to_exclude TEXT,
                willing_to_relocate TEXT,
                driving_license TEXT,
                visa_requirement TEXT,
                authorized_work_countries TEXT,
                veteran_status TEXT,
                disability TEXT,

                -- Arrays stored as JSON
                education TEXT,  -- JSON array of education entries
                work_experience TEXT,  -- JSON array of work experience entries
                skills TEXT,  -- JSON array of skills
                languages TEXT,  -- JSON array of languages
                certifications TEXT,  -- JSON array of certifications
                achievements TEXT,  -- JSON array of achievements

                -- Additional/Disclosures
                race_ethnicity TEXT,
                security_clearance TEXT,

                -- Metadata
                profile_name TEXT,
                creation_method TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        # Job applications table - tracks application status for analytics
        conn.execute("""
            CREATE TABLE IF NOT EXISTS job_applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                job_id TEXT NOT NULL,
                company TEXT,
                job_title TEXT,
                location TEXT,

                -- Application status: applied, screening, interview, offer, rejected
                status TEXT DEFAULT 'applied',

                -- Timestamps
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status_updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                -- Additional metadata
                notes TEXT,

                FOREIGN KEY (user_id) REFERENCES users(user_id),
                FOREIGN KEY (job_id) REFERENCES jobs(id),
                UNIQUE(user_id, job_id)
            )
        """)

        conn.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tokens_token ON auth_tokens(token)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_form_filling_jobs_user ON form_filling_jobs(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_form_filling_jobs_batch ON form_filling_jobs(batch_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_user_profiles_user ON user_profiles(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_job_applications_user ON job_applications(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_job_applications_status ON job_applications(status)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_job_applications_applied_at ON job_applications(applied_at)")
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
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """
    Dependency to get current authenticated user.
    Checks for auth token in:
    1. Authorization header (Bearer token)
    2. Cookie (auth_token)
    """
    token = None

    # First, try to get token from Authorization header
    if credentials:
        token = credentials.credentials
    # If not in header, check cookie (set by middleware)
    elif hasattr(request.state, "cookie_auth_token"):
        token = request.state.cookie_auth_token

    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")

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
        from form_filler_poc.services.user_memory import UserMemoryStore
        _memory_store = UserMemoryStore(persist_directory="./data/chromadb")
    return _memory_store


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "form-filler", "version": "0.2.0"}


# ============ Auth Endpoints ============

@app.post("/auth/signup", response_model=AuthResponse)
async def signup(request: SignupRequest, response: Response):
    """Create a new user account and optionally set auth cookie."""
    logger.info(f"[signup] Signup request received for email: {request.email}")

    user_id = str(uuid.uuid4())
    password_hash = hash_password(request.password)

    logger.info(f"[signup] Generated user_id: {user_id}")

    with get_db() as conn:
        # Check if email already exists
        existing = conn.execute(
            "SELECT user_id FROM users WHERE email = ?", (request.email,)
        ).fetchone()

        if existing:
            logger.warning(f"[signup] Email already registered: {request.email}")
            raise HTTPException(status_code=400, detail="Email already registered")

        # Create user
        conn.execute(
            """INSERT INTO users (user_id, email, password_hash, full_name)
               VALUES (?, ?, ?, ?)""",
            (user_id, request.email, password_hash, request.full_name)
        )
        logger.info(f"[signup] User created in database: {request.email}")

        # Generate token
        token = generate_token()
        expires_at = datetime.utcnow() + timedelta(days=7)

        conn.execute(
            """INSERT INTO auth_tokens (user_id, token, expires_at)
               VALUES (?, ?, ?)""",
            (user_id, token, expires_at.isoformat())
        )
        conn.commit()
        logger.info(f"[signup] Auth token generated for user: {user_id}")

    logger.info(f"[signup] ✓ User signed up successfully: {request.email} -> {user_id}")
    logger.info(f"[signup] Token: {token[:20]}... (expires: {expires_at})")

    # Set auth token as HTTP-only cookie
    response.set_cookie(
        key="auth_token",
        value=token,
        httponly=True,
        max_age=7 * 24 * 60 * 60,  # 7 days in seconds
        samesite="lax",
        secure=False  # Set to True in production with HTTPS
    )
    logger.info(f"[signup] Cookie set for user: {user_id}")

    return AuthResponse(
        user_id=user_id,
        email=request.email,
        token=token,
        expires_at=expires_at
    )


@app.post("/auth/login", response_model=AuthResponse)
async def login(request: LoginRequest, response: Response):
    """Login and get auth token with cookie."""
    logger.info(f"[login] Login request received for email: {request.email}")

    with get_db() as conn:
        row = conn.execute(
            "SELECT user_id, email, password_hash FROM users WHERE email = ?",
            (request.email,)
        ).fetchone()

        if not row:
            logger.warning(f"[login] User not found: {request.email}")
            raise HTTPException(status_code=401, detail="Invalid email or password")

        if not verify_password(request.password, row["password_hash"]):
            logger.warning(f"[login] Invalid password for user: {request.email}")
            raise HTTPException(status_code=401, detail="Invalid email or password")

        user_id = row["user_id"]
        logger.info(f"[login] User authenticated: {request.email} -> {user_id}")

        # Generate new token
        token = generate_token()
        expires_at = datetime.utcnow() + timedelta(days=7)

        conn.execute(
            """INSERT INTO auth_tokens (user_id, token, expires_at)
               VALUES (?, ?, ?)""",
            (user_id, token, expires_at.isoformat())
        )
        logger.info(f"[login] New auth token generated for user: {user_id}")

        # Update last login
        conn.execute(
            "UPDATE users SET last_login = ? WHERE user_id = ?",
            (datetime.utcnow().isoformat(), user_id)
        )
        conn.commit()
        logger.info(f"[login] Last login updated for user: {user_id}")

    logger.info(f"[login] ✓ User logged in successfully: {request.email}")
    logger.info(f"[login] Token: {token[:20]}... (expires: {expires_at})")

    # Set auth token as HTTP-only cookie
    response.set_cookie(
        key="auth_token",
        value=token,
        httponly=True,
        max_age=7 * 24 * 60 * 60,  # 7 days in seconds
        samesite="lax",
        secure=False  # Set to True in production with HTTPS
    )
    logger.info(f"[login] Cookie set for user: {user_id}")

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


@app.post("/auth/logout")
async def logout(response: Response, user: Dict = Depends(get_current_user)):
    """Logout user and clear auth cookie."""
    user_id = user["user_id"]

    # Clear the auth cookie
    response.delete_cookie(key="auth_token")

    logger.info(f"User logged out: {user_id}")

    return {"success": True, "message": "Logged out successfully"}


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
    Also saves to SQLite for persistence.
    """
    user_id = user["user_id"]
    memory = get_memory_store()

    # Convert to dict, removing None sections
    profile_dict = profile.model_dump(exclude_none=True)

    # Count fields
    total_fields = sum(len(section) for section in profile_dict.values())

    if total_fields == 0:
        raise HTTPException(status_code=400, detail="No profile data provided")

    # Store in vector DB (this triggers vectorization for LLM/agent)
    memory.add_sectioned_profile(user_id, profile_dict)

    # Save to SQLite for persistence
    personal = profile_dict.get("personal_details", {})
    contact = profile_dict.get("contact", {})
    education = profile_dict.get("education", {})
    work_exp = profile_dict.get("work_experience", {})
    skills_data = profile_dict.get("skills", {})
    certs = profile_dict.get("certifications", {})
    projects = profile_dict.get("projects", {})
    disclosures = profile_dict.get("disclosures", {})
    other = profile_dict.get("other", {})

    with get_db() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO user_profiles (
                user_id,
                first_name, last_name, gender, citizenship,
                email, phone, address, city, state, zip_code, country,
                linkedin, twitter, github, portfolio, other_url,
                current_salary, expected_salary, notice_period, total_experience,
                expected_joining_date, companies_to_exclude, willing_to_relocate,
                driving_license, visa_requirement, authorized_work_countries,
                veteran_status, disability,
                education, work_experience, skills, languages, certifications, achievements,
                race_ethnicity, security_clearance,
                profile_name, creation_method, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (
            user_id,
            # Personal details
            personal.get("first_name", ""),
            personal.get("last_name", ""),
            personal.get("gender", ""),
            personal.get("citizenship", ""),
            # Contact
            contact.get("email", ""),
            contact.get("phone", ""),
            contact.get("address", ""),
            contact.get("city", ""),
            contact.get("state", ""),
            contact.get("zip_code", ""),
            contact.get("country", ""),
            contact.get("linkedin", ""),
            contact.get("twitter", ""),
            contact.get("github", ""),
            contact.get("portfolio", ""),
            contact.get("other_url", ""),
            # Job preferences from "other" section
            other.get("current_salary", ""),
            other.get("expected_salary", ""),
            other.get("notice_period", ""),
            other.get("total_experience", ""),
            other.get("expected_joining_date", ""),
            other.get("companies_to_exclude", ""),
            other.get("willing_to_relocate", ""),
            other.get("driving_license", ""),
            other.get("visa_requirement", ""),
            other.get("authorized_work_countries", ""),
            # Disclosures
            disclosures.get("veteran_status", ""),
            disclosures.get("disability", ""),
            # Arrays as JSON
            json.dumps(education.get("entries", [])),
            json.dumps(work_exp.get("entries", [])),
            json.dumps(skills_data.get("list", [])),
            json.dumps(skills_data.get("languages", [])),
            json.dumps(certs.get("list", [])),
            json.dumps(projects.get("achievements", [])),
            # Additional disclosures
            disclosures.get("race_ethnicity", ""),
            disclosures.get("security_clearance", ""),
            # Metadata
            other.get("profile_name", "My Profile"),
            other.get("creation_method", "scratch"),
        ))
        conn.commit()

    sections_stored = list(profile_dict.keys())

    logger.info(f"Profile saved for user {user_id}: {total_fields} fields in {len(sections_stored)} sections")

    return {
        "success": True,
        "user_id": user_id,
        "sections_stored": sections_stored,
        "total_fields": total_fields,
        "message": "Profile data saved successfully"
    }


@app.get("/profile")
async def get_profile(user: Dict = Depends(get_current_user)):
    """Get current user's profile data from SQLite."""
    user_id = user["user_id"]

    # Fetch from SQLite
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM user_profiles WHERE user_id = ?",
            (user_id,)
        ).fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="No profile data found")

    # Convert SQLite row to SectionedProfileData format
    profile = {
        "personal_details": {
            "first_name": row["first_name"] or "",
            "last_name": row["last_name"] or "",
            "gender": row["gender"] or "",
            "citizenship": row["citizenship"] or "",
        },
        "contact": {
            "email": row["email"] or "",
            "phone": row["phone"] or "",
            "address": row["address"] or "",
            "city": row["city"] or "",
            "state": row["state"] or "",
            "zip_code": row["zip_code"] or "",
            "country": row["country"] or "",
            "linkedin": row["linkedin"] or "",
            "twitter": row["twitter"] or "",
            "github": row["github"] or "",
            "portfolio": row["portfolio"] or "",
            "other_url": row["other_url"] or "",
        },
        "education": {
            "entries": json.loads(row["education"]) if row["education"] else [],
        },
        "work_experience": {
            "entries": json.loads(row["work_experience"]) if row["work_experience"] else [],
        },
        "skills": {
            "list": json.loads(row["skills"]) if row["skills"] else [],
            "languages": json.loads(row["languages"]) if row["languages"] else [],
        },
        "certifications": {
            "list": json.loads(row["certifications"]) if row["certifications"] else [],
        },
        "projects": {
            "achievements": json.loads(row["achievements"]) if row["achievements"] else [],
        },
        "disclosures": {
            "race_ethnicity": row["race_ethnicity"] or "",
            "security_clearance": row["security_clearance"] or "",
            "veteran_status": row["veteran_status"] or "",
            "disability": row["disability"] or "",
        },
        "other": {
            "current_salary": row["current_salary"] or "",
            "expected_salary": row["expected_salary"] or "",
            "notice_period": row["notice_period"] or "",
            "total_experience": row["total_experience"] or "",
            "expected_joining_date": row["expected_joining_date"] or "",
            "companies_to_exclude": row["companies_to_exclude"] or "",
            "willing_to_relocate": row["willing_to_relocate"] or "",
            "driving_license": row["driving_license"] or "",
            "visa_requirement": row["visa_requirement"] or "",
            "authorized_work_countries": row["authorized_work_countries"] or "",
            "profile_name": row["profile_name"] or "My Profile",
            "creation_method": row["creation_method"] or "scratch",
        },
    }

    sections = [k for k, v in profile.items() if v]

    return {
        "user_id": user_id,
        "profile": profile,
        "sections": sections
    }


@app.post("/api/users/details")
async def save_user_details(
    request: Request,
    user: Dict = Depends(get_current_user)
):
    """
    Save user details and vectorize them in ChromaDB.

    Accepts raw JSON object as userDetails without strict validation.
    All data is vectorized for semantic search during form filling.
    """
    user_id = user["user_id"]
    user_email = user.get("email", "unknown")

    logger.info(f"[save_user_details] Endpoint called by user: {user_id} ({user_email})")

    try:
        # Get raw JSON body
        body = await request.json()
        logger.info(f"[save_user_details] Received request body with keys: {list(body.keys())}")

        # Extract userDetails from body
        user_details = body.get("userDetails", {})

        if not user_details:
            logger.warning(f"[save_user_details] No userDetails found in request body for user {user_id}")
            raise HTTPException(status_code=400, detail="userDetails is required in request body")

        # Log the structure of incoming data
        logger.info(f"[save_user_details] userDetails structure for user {user_id}:")
        logger.info(f"  - Top-level keys: {list(user_details.keys())}")

        # Count total fields
        total_fields = 0
        for key, value in user_details.items():
            if isinstance(value, dict):
                field_count = len(value)
                total_fields += field_count
                logger.info(f"  - Section '{key}': {field_count} fields")
            elif isinstance(value, list):
                total_fields += len(value)
                logger.info(f"  - Section '{key}': {len(value)} items (list)")
            else:
                total_fields += 1
                logger.info(f"  - Field '{key}': {type(value).__name__}")

        logger.info(f"[save_user_details] Total fields to vectorize: {total_fields}")

        # Get memory store
        logger.info(f"[save_user_details] Getting ChromaDB memory store...")
        memory = get_memory_store()
        logger.info(f"[save_user_details] Memory store retrieved successfully")

        # Vectorize the data in ChromaDB
        logger.info(f"[save_user_details] Starting vectorization for user {user_id}...")

        try:
            # Use add_sectioned_profile to handle the data intelligently
            memory.add_sectioned_profile(user_id, user_details)
            logger.info(f"[save_user_details] ✓ Vectorization completed successfully for user {user_id}")
        except Exception as vectorize_error:
            logger.error(f"[save_user_details] ✗ Vectorization failed for user {user_id}: {str(vectorize_error)}")
            logger.error(f"[save_user_details] Error type: {type(vectorize_error).__name__}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to vectorize user details: {str(vectorize_error)}"
            )

        # Get sections that were stored
        sections_stored = list(user_details.keys())
        logger.info(f"[save_user_details] Sections stored in ChromaDB: {sections_stored}")

        # Verify data was stored
        try:
            stored_data = memory.get_all_user_data(user_id)
            stored_sections = list(stored_data.keys())
            logger.info(f"[save_user_details] Verification - Sections in ChromaDB: {stored_sections}")
            logger.info(f"[save_user_details] Verification - Total fields in ChromaDB: {sum(len(v) for v in stored_data.values())}")
        except Exception as verify_error:
            logger.warning(f"[save_user_details] Could not verify stored data: {str(verify_error)}")

        response_data = {
            "success": True,
            "user_id": user_id,
            "sections_stored": sections_stored,
            "total_fields": total_fields,
            "message": "User details vectorized successfully in ChromaDB"
        }

        logger.info(f"[save_user_details] ✓ Request completed successfully for user {user_id}")
        logger.info(f"[save_user_details] Response: {response_data}")

        return response_data

    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"[save_user_details] ✗ Unexpected error for user {user_id}: {str(e)}")
        logger.error(f"[save_user_details] Error type: {type(e).__name__}")
        logger.exception(f"[save_user_details] Full traceback:")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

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
            """INSERT INTO form_filling_jobs (job_id, user_id, form_url, status)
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
                """INSERT INTO form_filling_jobs (job_id, user_id, form_url, company, job_title, batch_id, status, metadata)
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
            "SELECT * FROM form_filling_jobs WHERE job_id = ? AND user_id = ?",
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
            "UPDATE form_filling_jobs SET status = ?, started_at = ? WHERE job_id = ?",
            (JobStatus.RUNNING.value, datetime.utcnow().isoformat(), job_id)
        )
        conn.commit()

    try:
        from form_filler_poc.services.integrated_form_filler import IntegratedFormFiller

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
                """UPDATE form_filling_jobs SET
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
                """UPDATE form_filling_jobs SET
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
    from form_filler_poc.services.integrated_form_filler import IntegratedFormFiller

    logger.info(f"Starting batch {batch_id}: {len(job_ids)} jobs")

    for job_id in job_ids:
        # Get job details from DB
        with get_db() as conn:
            row = conn.execute(
                "SELECT form_url, metadata FROM form_filling_jobs WHERE job_id = ?",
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
                "UPDATE form_filling_jobs SET status = ?, started_at = ? WHERE job_id = ?",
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
                    """UPDATE form_filling_jobs SET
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
                    """UPDATE form_filling_jobs SET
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


# ============ Jobs Data Endpoints ============

class JobData(BaseModel):
    """Job listing data model."""
    id: str
    applicantsCount: Optional[int] = None
    applyUrl: Optional[str] = None
    benefits_0: Optional[str] = None
    companyAddress_addressCountry: Optional[str] = None
    companyAddress_addressLocality: Optional[str] = None
    companyAddress_addressRegion: Optional[str] = None
    companyAddress_postalCode: Optional[str] = None
    companyAddress_streetAddress: Optional[str] = None
    companyAddress_type: Optional[str] = None
    companyDescription: Optional[str] = None
    companyEmployeesCount: Optional[str] = None
    companyLinkedinUrl: Optional[str] = None
    companyLogo: Optional[str] = None
    companyName: Optional[str] = None
    companySlogan: Optional[str] = None
    companyWebsite: Optional[str] = None
    descriptionHtml: Optional[str] = None
    descriptionText: Optional[str] = None
    employmentType: Optional[str] = None
    inputUrl: Optional[str] = None
    link: Optional[str] = None
    industries: Optional[str] = None
    jobFunction: Optional[str] = None
    location: Optional[str] = None
    postedAt: Optional[str] = None
    refId: Optional[str] = None
    seniorityLevel: Optional[str] = None
    title: Optional[str] = None
    trackingId: Optional[str] = None
    salary: Optional[str] = None
    salaryInfo_0: Optional[str] = None
    salaryInfo_1: Optional[str] = None
    jobPosterName: Optional[str] = None
    jobPosterPhoto: Optional[str] = None
    jobPosterProfileUrl: Optional[str] = None
    jobPosterTitle: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class JobsListResponse(BaseModel):
    """Response model for jobs list."""
    total: int
    page: int
    page_size: int
    jobs: List[JobData]


async def get_current_user_optional(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Optional[Dict[str, Any]]:
    """
    Optional authentication dependency - returns user if authenticated, None otherwise.
    Checks for auth token in:
    1. Authorization header (Bearer token)
    2. Cookie (auth_token)
    """
    token = None

    # First, try to get token from Authorization header
    if credentials:
        token = credentials.credentials
    # If not in header, check cookie (set by middleware)
    elif hasattr(request.state, "cookie_auth_token"):
        token = request.state.cookie_auth_token

    if not token:
        return None

    with get_db() as conn:
        row = conn.execute(
            """SELECT u.user_id, u.email, u.full_name
               FROM auth_tokens t
               JOIN users u ON t.user_id = u.user_id
               WHERE t.token = ? AND t.expires_at > datetime('now')""",
            (token,)
        ).fetchone()

    if not row:
        return None

    return dict(row)


@app.get("/api/jobs", response_model=JobsListResponse)
async def get_jobs(
    page: int = 1,
    page_size: int = 20,
    company: Optional[str] = None,
    location: Optional[str] = None,
    employment_type: Optional[str] = None,
    title: Optional[str] = None,
    user: Optional[Dict] = Depends(get_current_user_optional)
):
    """
    Get jobs from the database with pagination and filtering.

    Authentication is optional - works with or without login.
    When authenticated (via Bearer token or cookie), user info is available.

    Args:
        page: Page number (default: 1)
        page_size: Number of jobs per page (default: 20, max: 100)
        company: Filter by company name (partial match)
        location: Filter by location (partial match)
        employment_type: Filter by employment type
        title: Filter by job title (partial match)
        user: Optional authenticated user (from token or cookie)

    Returns:
        JobsListResponse with paginated jobs data
    """
    # Log if user is authenticated
    if user:
        logger.info(f"Jobs fetched by authenticated user: {user['email']}")
    else:
        logger.info("Jobs fetched by anonymous user")
    # Validate pagination
    if page < 1:
        raise HTTPException(status_code=400, detail="Page must be >= 1")
    if page_size < 1 or page_size > 100:
        raise HTTPException(status_code=400, detail="Page size must be between 1 and 100")

    offset = (page - 1) * page_size

    # Build query with filters
    where_clauses = []
    params = []

    if company:
        where_clauses.append("companyName LIKE ?")
        params.append(f"%{company}%")

    if location:
        where_clauses.append("location LIKE ?")
        params.append(f"%{location}%")

    if employment_type:
        where_clauses.append("employmentType = ?")
        params.append(employment_type)

    if title:
        where_clauses.append("title LIKE ?")
        params.append(f"%{title}%")

    where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"

    with get_db() as conn:
        # Get total count
        count_query = f"SELECT COUNT(*) FROM jobs WHERE {where_sql}"
        cursor = conn.execute(count_query, params)
        total = cursor.fetchone()[0]

        # Get paginated jobs
        jobs_query = f"""
            SELECT * FROM jobs
            WHERE {where_sql}
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """
        cursor = conn.execute(jobs_query, params + [page_size, offset])
        rows = cursor.fetchall()

        jobs = [dict(row) for row in rows]

    return JobsListResponse(
        total=total,
        page=page,
        page_size=page_size,
        jobs=jobs
    )


@app.get("/api/jobs/{job_id}", response_model=JobData)
async def get_job_by_id(
    job_id: str,
    user: Optional[Dict] = Depends(get_current_user_optional)
):
    """
    Get a specific job by ID.

    Authentication is optional - works with or without login.
    When authenticated (via Bearer token or cookie), user info is available.

    Args:
        job_id: The job ID
        user: Optional authenticated user (from token or cookie)

    Returns:
        JobData for the requested job
    """
    # Log if user is authenticated
    if user:
        logger.info(f"Job {job_id} fetched by authenticated user: {user['email']}")
    else:
        logger.info(f"Job {job_id} fetched by anonymous user")
    with get_db() as conn:
        cursor = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
        row = cursor.fetchone()

        if not row:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

        return dict(row)


# ============ User Selected Jobs Endpoints ============

class SaveSelectedJobsRequest(BaseModel):
    """Request model for saving selected jobs."""
    job_ids: List[str] = Field(..., description="List of job IDs to save")
    session_id: str = Field(..., description="Session ID for this selection")


class SaveSelectedJobsResponse(BaseModel):
    """Response model for saving selected jobs."""
    success: bool
    saved_count: int
    skipped_count: int
    message: str


@app.post("/api/users/selected-jobs", response_model=SaveSelectedJobsResponse)
async def save_selected_jobs(
    request: SaveSelectedJobsRequest,
    user: dict = Depends(get_current_user)
):
    """
    Save selected jobs for a user in a session and add them to the Redis queue.

    Args:
        request: Contains job_ids and session_id
        user: Authenticated user from token

    Returns:
        SaveSelectedJobsResponse with count of saved/skipped jobs
    """
    user_id = user["user_id"]
    saved_count = 0
    skipped_count = 0
    jobs_to_queue = []

    logger.info("=" * 60)
    logger.info(f"[API] 📥 SAVING SELECTED JOBS")
    logger.info(f"[API]    User ID: {user_id}")
    logger.info(f"[API]    Job IDs: {request.job_ids}")
    logger.info(f"[API]    Session ID: {request.session_id}")
    logger.info("=" * 60)

    with get_db() as conn:
        for job_id in request.job_ids:
            try:
                # Check if job already exists for this user
                existing = conn.execute(
                    """SELECT 1 FROM user_selected_jobs
                       WHERE user_id = ? AND job_id = ?""",
                    (user_id, job_id)
                ).fetchone()

                if existing:
                    skipped_count += 1
                    logger.info(f"[API]    Job {job_id} already in DB, but will queue for processing")
                else:
                    # Insert new job
                    conn.execute(
                        """INSERT INTO user_selected_jobs
                           (user_id, job_id, session_id)
                           VALUES (?, ?, ?)""",
                        (user_id, job_id, request.session_id)
                    )
                    saved_count += 1

                # Always add to queue for processing (Redis handles deduplication)
                jobs_to_queue.append(job_id)

            except Exception as e:
                logger.error(f"Error saving job {job_id} for user {user_id}: {e}")
                skipped_count += 1

        conn.commit()

    # Also add saved jobs to Redis queue for processing
    queued_count = 0
    if jobs_to_queue:
        try:
            redis_queue = get_redis_queue()
            result = await redis_queue.add_jobs(user_id, jobs_to_queue)
            queued_count = result.get("queued", 0)

            logger.info("=" * 60)
            logger.info(f"[API] 📤 JOBS ADDED TO REDIS QUEUE")
            logger.info(f"[API]    User ID: {user_id}")
            logger.info(f"[API]    Jobs queued: {queued_count}")
            logger.info(f"[API]    Queue size: {result.get('queue_size', 0)}")
            logger.info("=" * 60)
        except Exception as e:
            logger.error(f"[API] ❌ Failed to add jobs to queue: {e}")

    return SaveSelectedJobsResponse(
        success=True,
        saved_count=saved_count,
        skipped_count=skipped_count,
        message=f"Saved {saved_count} jobs, skipped {skipped_count}. Queued {queued_count} for processing."
    )


@app.get("/api/users/selected-jobs")
async def get_selected_jobs(
    session_id: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """
    Get selected jobs for a user, optionally filtered by session.

    Args:
        session_id: Optional session ID to filter by
        user: Authenticated user from token

    Returns:
        List of selected jobs with details
    """
    user_id = user["user_id"]

    with get_db() as conn:
        if session_id:
            # Get jobs for specific session
            query = """
                SELECT usj.*, j.*
                FROM user_selected_jobs usj
                JOIN jobs j ON usj.job_id = j.id
                WHERE usj.user_id = ? AND usj.session_id = ?
                ORDER BY usj.selected_at DESC
            """
            cursor = conn.execute(query, (user_id, session_id))
        else:
            # Get all selected jobs for user
            query = """
                SELECT usj.*, j.*
                FROM user_selected_jobs usj
                JOIN jobs j ON usj.job_id = j.id
                WHERE usj.user_id = ?
                ORDER BY usj.selected_at DESC
            """
            cursor = conn.execute(query, (user_id,))

        rows = cursor.fetchall()
        jobs = [dict(row) for row in rows]

    return {
        "total": len(jobs),
        "session_id": session_id,
        "jobs": jobs
    }


# ============ Analytics Endpoints ============

@app.get("/api/analytics")
async def get_analytics(user: dict = Depends(get_current_user)):
    """Get analytics data for the current user's job applications."""
    user_id = user["user_id"]

    with get_db() as conn:
        # Get total counts by status
        status_counts = conn.execute("""
            SELECT status, COUNT(*) as count
            FROM job_applications
            WHERE user_id = ?
            GROUP BY status
        """, (user_id,)).fetchall()

        status_dict = {row["status"]: row["count"] for row in status_counts}
        total_applied = sum(status_dict.values())
        interviews = status_dict.get("interview", 0)
        offers = status_dict.get("offer", 0)
        rejections = status_dict.get("rejected", 0)
        screening = status_dict.get("screening", 0)
        applied_only = status_dict.get("applied", 0)

        # Get counts from last week for trend calculation
        last_week_counts = conn.execute("""
            SELECT status, COUNT(*) as count
            FROM job_applications
            WHERE user_id = ? AND applied_at >= datetime('now', '-14 days') AND applied_at < datetime('now', '-7 days')
            GROUP BY status
        """, (user_id,)).fetchall()

        last_week_dict = {row["status"]: row["count"] for row in last_week_counts}
        last_week_total = sum(last_week_dict.values())
        last_week_interviews = last_week_dict.get("interview", 0)
        last_week_offers = last_week_dict.get("offer", 0)
        last_week_rejections = last_week_dict.get("rejected", 0)

        # Calculate trends (percentage change)
        def calc_trend(current, previous):
            if previous == 0:
                return f"+{current}" if current > 0 else "0%"
            change = ((current - previous) / previous) * 100
            return f"+{int(change)}%" if change >= 0 else f"{int(change)}%"

        # Funnel data
        funnel = [
            {"stage": "Applied", "count": total_applied, "percentage": 100 if total_applied > 0 else 0},
            {"stage": "Screening", "count": screening + interviews + offers, "percentage": int(((screening + interviews + offers) / total_applied * 100) if total_applied > 0 else 0)},
            {"stage": "Interview", "count": interviews + offers, "percentage": int(((interviews + offers) / total_applied * 100) if total_applied > 0 else 0)},
            {"stage": "Offer", "count": offers, "percentage": int((offers / total_applied * 100) if total_applied > 0 else 0)},
        ]

        # Weekly activity (last 7 days)
        weekly_activity = conn.execute("""
            SELECT
                strftime('%w', applied_at) as day_of_week,
                COUNT(*) as count
            FROM job_applications
            WHERE user_id = ? AND applied_at >= datetime('now', '-7 days')
            GROUP BY strftime('%w', applied_at)
            ORDER BY strftime('%w', applied_at)
        """, (user_id,)).fetchall()

        # Map day numbers to day names
        day_names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
        weekly_dict = {row["day_of_week"]: row["count"] for row in weekly_activity}
        max_count = max(weekly_dict.values()) if weekly_dict else 1

        weekly_data = []
        for i, day in enumerate(day_names):
            count = weekly_dict.get(str(i), 0)
            height = int((count / max_count * 100)) if max_count > 0 else 0
            weekly_data.append({"day": day, "count": count, "height": f"{height}%"})

        # Recent activity (last 20 applications)
        recent = conn.execute("""
            SELECT company, job_title, status, applied_at, status_updated_at
            FROM job_applications
            WHERE user_id = ?
            ORDER BY status_updated_at DESC
            LIMIT 20
        """, (user_id,)).fetchall()

        recent_activity = []
        for row in recent:
            # Calculate relative date
            from datetime import datetime, timezone
            applied_str = row["status_updated_at"] or row["applied_at"]
            try:
                applied_dt = datetime.fromisoformat(applied_str.replace("Z", "+00:00"))
                now = datetime.now(timezone.utc)
                diff = now - applied_dt.replace(tzinfo=timezone.utc)
                if diff.days == 0:
                    date_str = "Today"
                elif diff.days == 1:
                    date_str = "Yesterday"
                else:
                    date_str = f"{diff.days} days ago"
            except:
                date_str = applied_str[:10] if applied_str else "Unknown"

            recent_activity.append({
                "company": row["company"] or "Unknown",
                "role": row["job_title"] or "Unknown",
                "status": row["status"].capitalize() if row["status"] else "Applied",
                "date": date_str
            })

        return {
            "stats": {
                "total_applied": total_applied,
                "total_applied_trend": calc_trend(total_applied, last_week_total),
                "interviews": interviews,
                "interviews_trend": calc_trend(interviews, last_week_interviews),
                "offers": offers,
                "offers_trend": calc_trend(offers, last_week_offers),
                "rejections": rejections,
                "rejections_trend": calc_trend(rejections, last_week_rejections)
            },
            "funnel": funnel,
            "weekly_activity": weekly_data,
            "recent_activity": recent_activity
        }


# ============ Application Queue Endpoints ============

class AddToQueueRequest(BaseModel):
    """Request model for adding jobs to the application queue."""
    job_ids: List[str] = Field(..., description="List of job IDs to add to queue")


class AddToQueueResponse(BaseModel):
    """Response model for adding jobs to queue."""
    success: bool
    queued: int
    skipped: int
    queue_size: int
    message: str


class QueueStatusResponse(BaseModel):
    """Response model for queue status."""
    pending: int
    total_queued: int
    total_completed: int
    total_failed: int


@app.post("/api/users/apply-queue", response_model=AddToQueueResponse)
async def add_jobs_to_queue(
    request: AddToQueueRequest,
    user: dict = Depends(get_current_user)
):
    """
    Add jobs to the application queue for automated form filling.

    This endpoint adds jobs to the Redis queue where the background worker
    will pick them up and process them using the auto-apply tool.

    Args:
        request: Contains list of job_ids to queue
        user: Authenticated user from token

    Returns:
        AddToQueueResponse with queue statistics
    """
    user_id = user["user_id"]

    logger.info("=" * 60)
    logger.info(f"[API] 📥 ADD TO QUEUE REQUEST")
    logger.info(f"[API]    User ID: {user_id}")
    logger.info(f"[API]    Jobs to queue: {len(request.job_ids)}")
    logger.info(f"[API]    Job IDs: {request.job_ids}")
    logger.info("=" * 60)

    try:
        redis_queue = get_redis_queue()
        result = await redis_queue.add_jobs(user_id, request.job_ids)

        logger.info(f"[API] ✅ JOBS ADDED TO QUEUE")
        logger.info(f"[API]    Queued: {result['queued']}")
        logger.info(f"[API]    Skipped: {result['skipped']}")
        logger.info(f"[API]    Queue Size: {result['queue_size']}")

        return AddToQueueResponse(
            success=True,
            queued=result['queued'],
            skipped=result['skipped'],
            queue_size=result['queue_size'],
            message=f"Added {result['queued']} jobs to queue, skipped {result['skipped']} (already queued)"
        )

    except Exception as e:
        logger.error(f"[API] ❌ Failed to add jobs to queue: {e}")
        logger.exception(e)
        raise HTTPException(status_code=500, detail=f"Failed to add jobs to queue: {str(e)}")


@app.get("/api/users/apply-queue/status", response_model=QueueStatusResponse)
async def get_queue_status(
    user: dict = Depends(get_current_user)
):
    """
    Get the current queue status for the authenticated user.

    Returns statistics about pending, completed, and failed jobs.

    Args:
        user: Authenticated user from token

    Returns:
        QueueStatusResponse with queue statistics
    """
    user_id = user["user_id"]

    try:
        redis_queue = get_redis_queue()
        status = await redis_queue.get_queue_status(user_id)

        logger.info(f"[API] Queue status for user {user_id}: {status}")

        return QueueStatusResponse(
            pending=status['pending'],
            total_queued=status['total_queued'],
            total_completed=status['total_completed'],
            total_failed=status['total_failed']
        )

    except Exception as e:
        logger.error(f"[API] Failed to get queue status: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get queue status: {str(e)}")


# ============ CLI Entry Point ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

