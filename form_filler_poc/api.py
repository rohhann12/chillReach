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
from datetime import datetime, timedelta, timezone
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

    # Configuration validation
    logger.info("")
    logger.info("=" * 80)
    logger.info("[API] 🔍 CONFIGURATION CHECK")
    logger.info("=" * 80)
    
    # Check required: GEMINI_API_KEY
    gemini_key = os.getenv("GEMINI_API_KEY")
    if not gemini_key:
        logger.warning("⚠️  GEMINI_API_KEY not set - Form filler will NOT work without this!")
        logger.warning("   Get it from: https://aistudio.google.com/apikey")
        logger.warning("   Add to .env: GEMINI_API_KEY=your_key_here")
    else:
        logger.info("✅ GEMINI_API_KEY: Configured")
    
    # Check optional: Google OAuth
    google_client_id = os.getenv("GOOGLE_CLIENT_ID")
    google_client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    if not google_client_id or not google_client_secret:
        logger.warning("⚠️  Google OAuth not configured - Email OTP extraction will NOT work")
        logger.warning("   See: GOOGLE_OAUTH_SETUP.md for step-by-step instructions")
        logger.warning("   Get credentials from: https://console.cloud.google.com/apis/credentials")
        logger.warning("   Add to .env:")
        logger.warning("     GOOGLE_CLIENT_ID=your_client_id.apps.googleusercontent.com")
        logger.warning("     GOOGLE_CLIENT_SECRET=your_client_secret")
        logger.warning("     GOOGLE_REDIRECT_URI=http://localhost:3000/api/auth/google/callback")
    else:
        logger.info("✅ Google OAuth: Configured")
        logger.info(f"   Client ID: {google_client_id[:30]}...")
    
    # Check Redis
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
    logger.info(f"✅ Redis URL: {redis_url}")
    
    logger.info("=" * 80)
    logger.info("")
    
    # Start worker
    try:
        redis_queue = get_redis_queue()
        await redis_queue.connect()

        _worker_instance = JobApplicationWorker(redis_queue)
        _worker_task = asyncio.create_task(_worker_instance.start())

        logger.info("=" * 80)
        logger.info("[API] 🚀 BACKGROUND WORKER STARTED")
        logger.info("[API]    Redis Queue: Connected")
        logger.info("[API]    Worker: Running")
        logger.info("[API]    Max Concurrent Jobs: 3")
        logger.info("[API]    Browser Mode: VISIBLE (you can watch jobs being processed!)")
        logger.info("=" * 80)
        logger.info("")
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
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "https://getyouplaced.live",
        "https://www.getyouplaced.live",
    ],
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
        # Check if jobs table exists and has correct schema
        # If table exists but missing employmentType column, add it
        try:
            cursor = conn.execute("PRAGMA table_info(jobs)")
            columns = [col[1] for col in cursor.fetchall()]
            
            # If jobs table exists but missing employmentType, add it
            if columns and "employmentType" not in columns:
                logger.info("Adding missing employmentType column to jobs table...")
                try:
                    conn.execute("ALTER TABLE jobs ADD COLUMN employmentType TEXT")
                    conn.commit()
                    logger.info("✓ Added employmentType column to jobs table")
                except sqlite3.OperationalError as e:
                    # Column might already exist or table doesn't exist yet
                    if "duplicate column" not in str(e).lower():
                        logger.warning(f"Could not add employmentType column: {e}")
        except sqlite3.OperationalError:
            # Table doesn't exist yet, will be created below
            pass

        # Check if user_selected_jobs table exists and has is_filled column
        try:
            cursor = conn.execute("PRAGMA table_info(user_selected_jobs)")
            columns = [col[1] for col in cursor.fetchall()]

            # If table exists but missing is_filled, add it
            if columns and "is_filled" not in columns:
                logger.info("Adding missing is_filled column to user_selected_jobs table...")
                try:
                    conn.execute("ALTER TABLE user_selected_jobs ADD COLUMN is_filled INTEGER DEFAULT 0")
                    conn.commit()
                    logger.info("✓ Added is_filled column to user_selected_jobs table")
                except sqlite3.OperationalError as e:
                    if "duplicate column" not in str(e).lower():
                        logger.warning(f"Could not add is_filled column: {e}")

            # Also check for filled_at column
            if columns and "filled_at" not in columns:
                logger.info("Adding missing filled_at column to user_selected_jobs table...")
                try:
                    conn.execute("ALTER TABLE user_selected_jobs ADD COLUMN filled_at TIMESTAMP")
                    conn.commit()
                    logger.info("✓ Added filled_at column to user_selected_jobs table")
                except sqlite3.OperationalError as e:
                    if "duplicate column" not in str(e).lower():
                        logger.warning(f"Could not add filled_at column: {e}")
        except sqlite3.OperationalError:
            # Table doesn't exist yet, will be created below
            pass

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

        # Saved jobs table - for bookmarking jobs for later
        conn.execute("""
            CREATE TABLE IF NOT EXISTS saved_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                job_id TEXT NOT NULL,
                saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                notes TEXT,
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                FOREIGN KEY (job_id) REFERENCES jobs(id),
                UNIQUE(user_id, job_id)
            )
        """)

        # Agent actions table - tracks all agent actions for debugging/visibility
        conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                action_type TEXT NOT NULL,
                action_data TEXT,
                field_name TEXT,
                field_value TEXT,
                status TEXT,
                error_message TEXT,
                page_url TEXT,
                page_section TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (job_id) REFERENCES form_filling_jobs(job_id),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        # Form field fills table - tracks what agent filled for each application
        conn.execute("""
            CREATE TABLE IF NOT EXISTS form_field_fills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                field_name TEXT NOT NULL,
                field_label TEXT,
                field_type TEXT,
                filled_value TEXT,
                source TEXT,
                confidence TEXT,
                page_section TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (job_id) REFERENCES form_filling_jobs(job_id),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        # Google OAuth tokens table - for Gmail access
        conn.execute("""
            CREATE TABLE IF NOT EXISTS google_oauth_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT UNIQUE NOT NULL,
                access_token TEXT NOT NULL,
                refresh_token TEXT,
                token_type TEXT,
                expires_at TIMESTAMP,
                scopes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        # User selected jobs - tracks which jobs users have selected to apply to
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_selected_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                job_id TEXT NOT NULL,
                session_id TEXT,
                is_filled INTEGER DEFAULT 0,
                selected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                filled_at TIMESTAMP,
                UNIQUE(user_id, job_id),
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                FOREIGN KEY (job_id) REFERENCES jobs(id)
            )
        """)

        # Cold email templates table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cold_email_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                name TEXT NOT NULL,
                subject TEXT NOT NULL,
                body TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        # Cold email contacts table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cold_email_contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                name TEXT NOT NULL,
                company TEXT,
                sector TEXT,
                email TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        # Cold email send log
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cold_email_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                contact_id INTEGER NOT NULL,
                template_id INTEGER NOT NULL,
                sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'sent',
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                FOREIGN KEY (contact_id) REFERENCES cold_email_contacts(id),
                FOREIGN KEY (template_id) REFERENCES cold_email_templates(id)
            )
        """)

        # Founders table - stores founder contacts for cold email outreach
        conn.execute("""
            CREATE TABLE IF NOT EXISTS founders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                company TEXT,
                sector TEXT,
                linkedin_url TEXT,
                funding_stage TEXT,
                location TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Jobs table - stores job listings from scrapers
        # Note: Uses camelCase column names to match scraped data format
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                -- Primary Key
                id TEXT PRIMARY KEY,

                -- Applicants & Apply
                applicantsCount INTEGER,
                applyUrl TEXT,

                -- Benefits
                benefits_0 TEXT,

                -- Company Address
                companyAddress_addressCountry TEXT,
                companyAddress_addressLocality TEXT,
                companyAddress_addressRegion TEXT,
                companyAddress_postalCode TEXT,
                companyAddress_streetAddress TEXT,
                companyAddress_type TEXT,

                -- Company Information
                companyDescription TEXT,
                companyEmployeesCount TEXT,
                companyLinkedinUrl TEXT,
                companyLogo TEXT,
                companyName TEXT,
                companySlogan TEXT,
                companyWebsite TEXT,

                -- Job Description
                descriptionHtml TEXT,
                descriptionText TEXT,

                -- Employment Details
                employmentType TEXT,

                -- URLs & Links
                inputUrl TEXT,
                link TEXT,

                -- Job Details
                industries TEXT,
                jobFunction TEXT,
                location TEXT,
                postedAt TEXT,
                refId TEXT,
                seniorityLevel TEXT,
                title TEXT,
                trackingId TEXT,

                -- Salary Information
                salary TEXT,
                salaryInfo_0 TEXT,
                salaryInfo_1 TEXT,

                -- Job Poster Information
                jobPosterName TEXT,
                jobPosterPhoto TEXT,
                jobPosterProfileUrl TEXT,
                jobPosterTitle TEXT,

                -- Timestamps
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes for jobs table
        conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_id ON jobs(id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_companyName ON jobs(companyName)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_title ON jobs(title)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_location ON jobs(location)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_postedAt ON jobs(postedAt)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_employmentType ON jobs(employmentType)")

        conn.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tokens_token ON auth_tokens(token)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_form_filling_jobs_user ON form_filling_jobs(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_form_filling_jobs_batch ON form_filling_jobs(batch_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_user_profiles_user ON user_profiles(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_job_applications_user ON job_applications(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_job_applications_status ON job_applications(status)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_job_applications_applied_at ON job_applications(applied_at)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_saved_jobs_user ON saved_jobs(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_saved_jobs_saved_at ON saved_jobs(saved_at)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_agent_actions_job ON agent_actions(job_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_agent_actions_user ON agent_actions(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_agent_actions_timestamp ON agent_actions(timestamp)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_form_field_fills_job ON form_field_fills(job_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_form_field_fills_user ON form_field_fills(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_google_oauth_user ON google_oauth_tokens(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_user_selected_jobs_user ON user_selected_jobs(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_user_selected_jobs_job ON user_selected_jobs(job_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_user_selected_jobs_filled ON user_selected_jobs(is_filled)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_cold_email_templates_user ON cold_email_templates(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_cold_email_contacts_user ON cold_email_contacts(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_cold_email_logs_user ON cold_email_logs(user_id)")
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


# ============ Cold Email Models ============

class ColdEmailTemplateCreate(BaseModel):
    """Create a cold email template."""
    name: str
    subject: str
    body: str


class ColdEmailTemplateUpdate(BaseModel):
    """Update a cold email template."""
    name: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None


class ColdEmailTemplate(BaseModel):
    """Cold email template response."""
    id: int
    name: str
    subject: str
    body: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class ColdEmailContactCreate(BaseModel):
    """Create a cold email contact."""
    name: str
    company: Optional[str] = None
    sector: Optional[str] = None
    email: str


class ColdEmailContact(BaseModel):
    """Cold email contact response."""
    id: int
    name: str
    company: Optional[str] = None
    sector: Optional[str] = None
    email: str
    created_at: Optional[datetime] = None


class SendColdEmailRequest(BaseModel):
    """Request to send cold emails."""
    contact_ids: List[int]
    template_id: int


class Founder(BaseModel):
    """Founder contact for cold email outreach."""
    id: int
    name: str
    email: str
    company: Optional[str] = None
    sector: Optional[str] = None
    linkedin_url: Optional[str] = None
    funding_stage: Optional[str] = None
    location: Optional[str] = None
    created_at: Optional[datetime] = None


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


@app.get("/jobs/{job_id}/actions")
async def get_job_actions(
    job_id: str,
    limit: int = 100,
    user: Dict = Depends(get_current_user)
):
    """Get agent actions for a form filling job - shows what the agent did step by step."""
    user_id = user["user_id"]

    with get_db() as conn:
        # Verify job belongs to user
        job = conn.execute(
            "SELECT job_id FROM form_filling_jobs WHERE job_id = ? AND user_id = ?",
            (job_id, user_id)
        ).fetchone()

        if not job:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

        rows = conn.execute(
            """SELECT id, action_type, action_data, field_name, field_value,
                      status, error_message, page_url, page_section, timestamp
               FROM agent_actions
               WHERE job_id = ? AND user_id = ?
               ORDER BY timestamp ASC
               LIMIT ?""",
            (job_id, user_id, limit)
        ).fetchall()

    actions = []
    for row in rows:
        actions.append({
            "id": row["id"],
            "action_type": row["action_type"],
            "action_data": row["action_data"],
            "field_name": row["field_name"],
            "field_value": row["field_value"],
            "status": row["status"],
            "error": row["error_message"],
            "page_url": row["page_url"],
            "page_section": row["page_section"],
            "timestamp": row["timestamp"]
        })

    return {"job_id": job_id, "actions": actions, "count": len(actions)}


@app.get("/jobs/{job_id}/filled-fields")
async def get_job_filled_fields(
    job_id: str,
    user: Dict = Depends(get_current_user)
):
    """Get all fields filled by the agent for a form filling job."""
    user_id = user["user_id"]

    with get_db() as conn:
        # Verify job belongs to user
        job = conn.execute(
            "SELECT job_id FROM form_filling_jobs WHERE job_id = ? AND user_id = ?",
            (job_id, user_id)
        ).fetchone()

        if not job:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

        rows = conn.execute(
            """SELECT id, field_name, field_label, field_type, filled_value,
                      source, confidence, page_section, timestamp
               FROM form_field_fills
               WHERE job_id = ? AND user_id = ?
               ORDER BY timestamp ASC""",
            (job_id, user_id)
        ).fetchall()

    fields = []
    for row in rows:
        fields.append({
            "id": row["id"],
            "field_name": row["field_name"],
            "field_label": row["field_label"],
            "field_type": row["field_type"],
            "filled_value": row["filled_value"],
            "source": row["source"],
            "confidence": row["confidence"],
            "page_section": row["page_section"],
            "timestamp": row["timestamp"]
        })

    return {"job_id": job_id, "fields": fields, "count": len(fields)}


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


# ============ Dashboard Endpoint ============

# Profile completion calculation based on required sections only
# Mirrors the frontend calculation in ui/app/profile/page.tsx
REQUIRED_PROFILE_SECTIONS = {
    "personal_details": ["first_name", "last_name", "email", "phone"],
    "work_experience": ["role", "company"],  # Per entry, minimum 2 fields
    "education": ["degree", "institution"],  # Per entry, minimum 2 fields
    "skills": ["list"],  # Must have at least one skill
}

PROFILE_SUGGESTIONS = {
    "first_name": "Add your first name to personalize your applications.",
    "last_name": "Add your last name for a complete profile.",
    "email": "Add your email so recruiters can reach out with opportunities.",
    "phone": "Add your phone number so recruiters can contact you directly.",
    "education": "Add your education history to showcase your qualifications.",
    "work_experience": "Add your work experience to highlight your professional background.",
    "skills": "Add your skills to match with the right job opportunities.",
}


@app.get("/api/dashboard")
async def get_dashboard(user: dict = Depends(get_current_user)):
    """Get comprehensive dashboard data for the authenticated user."""
    user_id = user["user_id"]

    with get_db() as conn:
        # ============ Stats ============

        # Forms filled (completed form filling jobs)
        forms_filled = conn.execute("""
            SELECT COUNT(*) as count FROM form_filling_jobs
            WHERE user_id = ? AND status = 'completed'
        """, (user_id,)).fetchone()["count"]

        # In progress (pending or in_progress form filling jobs)
        in_progress = conn.execute("""
            SELECT COUNT(*) as count FROM form_filling_jobs
            WHERE user_id = ? AND status IN ('pending', 'in_progress')
        """, (user_id,)).fetchone()["count"]

        # Cold emails sent (from cold_email_logs table)
        cold_emails_sent = conn.execute("""
            SELECT COUNT(*) as count FROM cold_email_logs
            WHERE user_id = ? AND status = 'sent'
        """, (user_id,)).fetchone()["count"]

        # Offers received
        offers_received = conn.execute("""
            SELECT COUNT(*) as count FROM job_applications
            WHERE user_id = ? AND status = 'offer'
        """, (user_id,)).fetchone()["count"]

        # ============ Profile Completion ============
        # Calculate profile completion based on required fields only
        # This matches the frontend calculation in ui/app/profile/page.tsx

        profile_row = conn.execute("""
            SELECT first_name, last_name, email, phone, education, work_experience, skills
            FROM user_profiles WHERE user_id = ?
        """, (user_id,)).fetchone()

        missing_fields = []
        total_required_fields = 0
        filled_required_fields = 0

        if profile_row:
            # 1. Personal Details - 4 required fields (first_name, last_name, email, phone)
            for field in REQUIRED_PROFILE_SECTIONS['personal_details']:
                total_required_fields += 1
                value = profile_row[field]
                if value and str(value).strip():
                    filled_required_fields += 1
                else:
                    missing_fields.append(field)

            # 2. Work Experience - Parse JSON and check entries
            work_exp_json = profile_row['work_experience']
            if work_exp_json:
                try:
                    work_entries = json.loads(work_exp_json) if isinstance(work_exp_json, str) else work_exp_json
                    if work_entries and len(work_entries) > 0:
                        # Count required fields per entry (role and company)
                        for entry in work_entries:
                            for field in REQUIRED_PROFILE_SECTIONS['work_experience']:
                                total_required_fields += 1
                                value = entry.get(field, '')
                                if value and str(value).strip():
                                    filled_required_fields += 1
                                else:
                                    missing_fields.append(f'work_experience.{field}')
                    else:
                        # Empty array
                        total_required_fields += 2
                        missing_fields.append('work_experience')
                except:
                    # Failed to parse
                    total_required_fields += 2
                    missing_fields.append('work_experience')
            else:
                # No work experience at all
                total_required_fields += 2
                missing_fields.append('work_experience')

            # 3. Education - Parse JSON and check first entry
            education_json = profile_row['education']
            if education_json:
                try:
                    edu_entries = json.loads(education_json) if isinstance(education_json, str) else education_json
                    if edu_entries and len(edu_entries) > 0:
                        first_edu = edu_entries[0]
                        for field in REQUIRED_PROFILE_SECTIONS['education']:
                            total_required_fields += 1
                            value = first_edu.get(field, '')
                            if value and str(value).strip():
                                filled_required_fields += 1
                            else:
                                missing_fields.append(f'education.{field}')
                    else:
                        # Empty array
                        total_required_fields += 2
                        missing_fields.append('education')
                except:
                    # Failed to parse
                    total_required_fields += 2
                    missing_fields.append('education')
            else:
                # No education at all
                total_required_fields += 2
                missing_fields.append('education')

            # 4. Skills - Parse JSON and check if has at least one
            skills_json = profile_row['skills']
            total_required_fields += 1
            if skills_json:
                try:
                    skill_list = json.loads(skills_json) if isinstance(skills_json, str) else skills_json
                    if skill_list and len(skill_list) > 0:
                        filled_required_fields += 1
                    else:
                        missing_fields.append('skills')
                except:
                    missing_fields.append('skills')
            else:
                missing_fields.append('skills')
        else:
            # No profile at all
            missing_fields = ['first_name', 'last_name', 'email', 'phone', 'work_experience', 'education', 'skills']
            total_required_fields = 4 + 2 + 2 + 1  # personal (4) + work (2) + edu (2) + skills (1) = 9
            filled_required_fields = 0

        percentage = int((filled_required_fields / total_required_fields) * 100) if total_required_fields > 0 else 0

        # Get suggestion for the first missing field
        suggestion = None
        if missing_fields:
            first_missing = missing_fields[0]
            base_field = first_missing.split('.')[0]
            suggestion = PROFILE_SUGGESTIONS.get(base_field, f"Complete your {base_field.replace('_', ' ')} to improve your profile.")

        # ============ Recent Applications ============

        # Get recent applications from form_filling_jobs table, sorted by created_at
        # Note: jobs table uses camelCase (employmentType), not snake_case
        recent_apps = conn.execute("""
            SELECT
                ff.job_id as id,
                ff.job_title as title,
                ff.company,
                ff.status,
                ff.created_at,
                j.employmentType as type,
                j.location
            FROM form_filling_jobs ff
            LEFT JOIN jobs j ON ff.job_id = j.id
            WHERE ff.user_id = ?
            ORDER BY ff.created_at DESC
            LIMIT 6
        """, (user_id,)).fetchall()

        recent_applications = []
        for app in recent_apps:
            # Map status to frontend expected values
            status_map = {
                "pending": "Pending",
                "in_progress": "In Progress",
                "completed": "Applied",
                "failed": "Failed"
            }
            status = status_map.get(app["status"], "Applied")

            recent_applications.append({
                "id": app["id"] or str(len(recent_applications)),
                "title": app["title"] or "Unknown Position",
                "company": app["company"] or "Unknown Company",
                "location": app["location"] or "Remote",
                "type": app["type"] or "Full-time",
                "experience": "Entry Level",  # Default, can be enhanced
                "status": status,
                "created_at": app["created_at"] or datetime.now(timezone.utc).isoformat()
            })

        return {
            "stats": {
                "forms_filled": forms_filled,
                "in_progress": in_progress,
                "cold_emails_sent": cold_emails_sent,
                "offers_received": offers_received
            },
            "profile_completion": {
                "percentage": percentage,
                "missing_fields": missing_fields,
                "suggestion": suggestion
            },
            "recent_applications": recent_applications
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


# ============ Application Status Update Endpoint ============

class UpdateApplicationStatusRequest(BaseModel):
    """Request model for updating application status."""
    status: str = Field(..., description="New status: pending, in_progress, completed, failed")


@app.patch("/api/applications/{application_id}/status")
async def update_application_status(
    application_id: str,
    request: UpdateApplicationStatusRequest,
    user: dict = Depends(get_current_user)
):
    """
    Update the status of a form filling job/application.

    Args:
        application_id: The application/job ID
        request: Contains the new status
        user: Authenticated user from token

    Returns:
        Success response with updated status
    """
    user_id = user["user_id"]
    valid_statuses = ["pending", "in_progress", "completed", "failed"]

    if request.status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
        )

    with get_db() as conn:
        # Update the form_filling_jobs table
        result = conn.execute(
            """UPDATE form_filling_jobs
               SET status = ?, completed_at = CASE WHEN ? IN ('completed', 'failed') THEN datetime('now') ELSE completed_at END
               WHERE job_id = ? AND user_id = ?""",
            (request.status, request.status, application_id, user_id)
        )
        conn.commit()

        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Application not found")

    logger.info(f"Application {application_id} status updated to {request.status} by user {user_id}")

    return {
        "success": True,
        "application_id": application_id,
        "status": request.status,
        "message": f"Status updated to {request.status}"
    }


@app.get("/api/applications")
async def get_applications(
    page: int = 1,
    page_size: int = 50,
    status: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """
    Get all applications (form filling jobs) for the authenticated user.

    Args:
        page: Page number (default: 1)
        page_size: Number of items per page (default: 50)
        status: Optional filter by status (pending, in_progress, completed, failed)
        user: Authenticated user from token

    Returns:
        List of applications with details
    """
    user_id = user["user_id"]
    offset = (page - 1) * page_size

    with get_db() as conn:
        # Build query with optional status filter
        base_query = """
            SELECT job_id, form_url, company, job_title, status,
                   created_at, started_at, completed_at,
                   confirmation_detected, error_message, fields_filled, metadata
            FROM form_filling_jobs
            WHERE user_id = ?
        """
        count_query = "SELECT COUNT(*) FROM form_filling_jobs WHERE user_id = ?"
        params = [user_id]

        if status:
            base_query += " AND status = ?"
            count_query += " AND status = ?"
            params.append(status)

        # Get total count
        total = conn.execute(count_query, params).fetchone()[0]

        # Get paginated results
        base_query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([page_size, offset])

        rows = conn.execute(base_query, params).fetchall()

    applications = []
    for row in rows:
        # Parse fields_filled JSON if present
        filled_fields = []
        if row["fields_filled"]:
            try:
                filled_fields = json.loads(row["fields_filled"])
            except:
                pass

        # Determine result based on status and confirmation
        result = None
        if row["status"] == "completed":
            result = "success" if row["confirmation_detected"] else "failure"
        elif row["status"] == "failed":
            result = "failure"

        # Format appliedAt time
        applied_at = None
        if row["completed_at"]:
            try:
                dt = datetime.fromisoformat(row["completed_at"].replace('Z', '+00:00'))
                applied_at = dt.strftime("%I:%M %p").lstrip("0")
            except:
                applied_at = row["completed_at"]

        applications.append({
            "id": row["job_id"],
            "title": row["job_title"] or "Unknown Position",
            "company": row["company"] or "Unknown Company",
            "location": "Remote",  # Default, could be extracted from metadata
            "status": row["status"],
            "result": result,
            "appliedAt": applied_at,
            "createdAt": row["created_at"],
            "form_url": row["form_url"],
            "error": row["error_message"],
            "fields_filled_count": len(filled_fields) if isinstance(filled_fields, list) else 0,
        })

    return {
        "applications": applications,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size
    }


@app.get("/api/applications/recent")
async def get_recent_applications(
    limit: int = 6,
    user: dict = Depends(get_current_user)
):
    """
    Get recent applications for dashboard display.

    Args:
        limit: Number of recent applications to return (default: 6)
        user: Authenticated user from token

    Returns:
        List of recent applications
    """
    user_id = user["user_id"]

    with get_db() as conn:
        rows = conn.execute(
            """SELECT job_id, form_url, company, job_title, status,
                      created_at, confirmation_detected
               FROM form_filling_jobs
               WHERE user_id = ?
               ORDER BY created_at DESC
               LIMIT ?""",
            (user_id, limit)
        ).fetchall()

    applications = []
    for row in rows:
        # Map status to display format
        status_map = {
            "pending": "In Progress",
            "in_progress": "In Progress",
            "completed": "Applied",
            "failed": "Rejected"
        }

        applications.append({
            "id": row["job_id"],
            "title": row["job_title"] or "Unknown Position",
            "company": row["company"] or "Unknown Company",
            "location": "Remote",
            "type": "Full-time",
            "experience": "",
            "status": status_map.get(row["status"], "In Progress"),
            "created_at": row["created_at"],
        })

    return {"applications": applications}


@app.get("/api/applications/{application_id}")
async def get_application_details(
    application_id: str,
    user: dict = Depends(get_current_user)
):
    """
    Get detailed information about a specific application including filled fields.

    Args:
        application_id: The application/job ID
        user: Authenticated user from token

    Returns:
        Application details with AI-generated content and filled fields
    """
    user_id = user["user_id"]

    with get_db() as conn:
        # Get application details
        app_row = conn.execute(
            """SELECT job_id, form_url, company, job_title, status,
                      created_at, started_at, completed_at,
                      confirmation_detected, error_message, fields_filled, metadata
               FROM form_filling_jobs
               WHERE job_id = ? AND user_id = ?""",
            (application_id, user_id)
        ).fetchone()

        if not app_row:
            raise HTTPException(status_code=404, detail="Application not found")

        # Get filled fields from form_field_fills table
        filled_fields = conn.execute(
            """SELECT field_name, field_label, field_type, filled_value, source, confidence
               FROM form_field_fills
               WHERE job_id = ? AND user_id = ?
               ORDER BY timestamp""",
            (application_id, user_id)
        ).fetchall()

        # Get agent actions for this job
        actions = conn.execute(
            """SELECT action_type, field_name, field_value, status, timestamp
               FROM agent_actions
               WHERE job_id = ? AND user_id = ?
               ORDER BY timestamp""",
            (application_id, user_id)
        ).fetchall()

    # Build response
    result = None
    if app_row["status"] == "completed":
        result = "success" if app_row["confirmation_detected"] else "failure"
    elif app_row["status"] == "failed":
        result = "failure"

    # Format appliedAt time
    applied_at = None
    if app_row["completed_at"]:
        try:
            dt = datetime.fromisoformat(app_row["completed_at"].replace('Z', '+00:00'))
            applied_at = dt.strftime("%I:%M %p").lstrip("0")
        except:
            applied_at = app_row["completed_at"]

    # Build AI details from filled fields
    ai_details = {
        "answers": {},
        "customizations": []
    }

    for field in filled_fields:
        field_name = field["field_label"] or field["field_name"]
        ai_details["answers"][field_name] = field["filled_value"]
        if field["source"] == "chromadb":
            ai_details["customizations"].append(f"Auto-filled {field_name} from profile")

    return {
        "id": app_row["job_id"],
        "title": app_row["job_title"] or "Unknown Position",
        "company": app_row["company"] or "Unknown Company",
        "location": "Remote",
        "status": app_row["status"],
        "result": result,
        "appliedAt": applied_at,
        "createdAt": app_row["created_at"],
        "form_url": app_row["form_url"],
        "error": app_row["error_message"],
        "aiGeneratedDetails": ai_details,
        "filled_fields": [
            {
                "field_name": f["field_name"],
                "field_label": f["field_label"],
                "field_type": f["field_type"],
                "filled_value": f["filled_value"],
                "source": f["source"],
                "confidence": f["confidence"]
            }
            for f in filled_fields
        ],
        "actions_count": len(actions)
    }


@app.get("/api/applications/ids")
async def get_applied_job_ids(
    filled_only: bool = False,
    user: dict = Depends(get_current_user)
):
    """
    Get all applied job IDs for the authenticated user.
    Useful for filtering out already-applied jobs from the job listing.

    Args:
        filled_only: If True, only return jobs where is_filled=1
        user: Authenticated user from token

    Returns:
        List of job IDs that user has applied to or selected
    """
    user_id = user["user_id"]

    with get_db() as conn:
        # Get jobs from user_selected_jobs (selected for application)
        if filled_only:
            query = "SELECT job_id FROM user_selected_jobs WHERE user_id = ? AND is_filled = 1"
        else:
            query = "SELECT job_id FROM user_selected_jobs WHERE user_id = ?"
        rows = conn.execute(query, (user_id,)).fetchall()

        # Also get any jobs from form_filling_jobs that might not be in user_selected_jobs
        form_rows = conn.execute(
            "SELECT job_id FROM form_filling_jobs WHERE user_id = ?",
            (user_id,)
        ).fetchall()

        # Also get jobs from job_applications table
        app_rows = conn.execute(
            "SELECT job_id FROM job_applications WHERE user_id = ?",
            (user_id,)
        ).fetchall()

        # Combine all sets of job IDs (ensure all are strings for consistent comparison)
        job_ids = set(str(row["job_id"]) for row in rows if row["job_id"])
        job_ids.update(str(row["job_id"]) for row in form_rows if row["job_id"])
        job_ids.update(str(row["job_id"]) for row in app_rows if row["job_id"])

    return {"job_ids": list(job_ids)}


# ============ Saved Jobs Endpoints ============

class SaveJobRequest(BaseModel):
    """Request model for saving a job."""
    job_id: str = Field(..., description="Job ID to save")
    notes: Optional[str] = Field(None, description="Optional notes about the job")


class SaveJobResponse(BaseModel):
    """Response model for saving a job."""
    success: bool
    message: str
    saved_at: Optional[str] = None


class SavedJobsListResponse(BaseModel):
    """Response model for listing saved jobs."""
    total: int
    jobs: List[Dict[str, Any]]


@app.post("/api/saved-jobs", response_model=SaveJobResponse)
async def save_job(
    request: SaveJobRequest,
    user: dict = Depends(get_current_user)
):
    """
    Save a job to the user's saved jobs list.

    Args:
        request: Contains job_id and optional notes
        user: Authenticated user from token

    Returns:
        SaveJobResponse with success status
    """
    user_id = user["user_id"]

    with get_db() as conn:
        # Check if already saved
        existing = conn.execute(
            "SELECT 1 FROM saved_jobs WHERE user_id = ? AND job_id = ?",
            (user_id, request.job_id)
        ).fetchone()

        if existing:
            return SaveJobResponse(
                success=False,
                message="Job already saved"
            )

        # Save the job
        saved_at = datetime.utcnow().isoformat()
        conn.execute(
            """INSERT INTO saved_jobs (user_id, job_id, saved_at, notes)
               VALUES (?, ?, ?, ?)""",
            (user_id, request.job_id, saved_at, request.notes)
        )
        conn.commit()

    logger.info(f"Job {request.job_id} saved for user {user_id}")

    return SaveJobResponse(
        success=True,
        message="Job saved successfully",
        saved_at=saved_at
    )


@app.delete("/api/saved-jobs/{job_id}", response_model=SaveJobResponse)
async def unsave_job(
    job_id: str,
    user: dict = Depends(get_current_user)
):
    """
    Remove a job from the user's saved jobs list.

    Args:
        job_id: The job ID to unsave
        user: Authenticated user from token

    Returns:
        SaveJobResponse with success status
    """
    user_id = user["user_id"]

    with get_db() as conn:
        result = conn.execute(
            "DELETE FROM saved_jobs WHERE user_id = ? AND job_id = ?",
            (user_id, job_id)
        )
        conn.commit()

        if result.rowcount == 0:
            return SaveJobResponse(
                success=False,
                message="Job was not saved"
            )

    logger.info(f"Job {job_id} unsaved for user {user_id}")

    return SaveJobResponse(
        success=True,
        message="Job removed from saved list"
    )


@app.get("/api/saved-jobs", response_model=SavedJobsListResponse)
async def get_saved_jobs(
    page: int = 1,
    page_size: int = 20,
    user: dict = Depends(get_current_user)
):
    """
    Get all saved jobs for the authenticated user.

    Args:
        page: Page number (default: 1)
        page_size: Number of jobs per page (default: 20, max: 100)
        user: Authenticated user from token

    Returns:
        SavedJobsListResponse with paginated saved jobs
    """
    user_id = user["user_id"]

    if page < 1:
        raise HTTPException(status_code=400, detail="Page must be >= 1")
    if page_size < 1 or page_size > 100:
        raise HTTPException(status_code=400, detail="Page size must be between 1 and 100")

    offset = (page - 1) * page_size

    with get_db() as conn:
        # Get total count
        total = conn.execute(
            "SELECT COUNT(*) FROM saved_jobs WHERE user_id = ?",
            (user_id,)
        ).fetchone()[0]

        # Get saved jobs with job details
        rows = conn.execute(
            """SELECT sj.saved_at, sj.notes, j.*
               FROM saved_jobs sj
               JOIN jobs j ON sj.job_id = j.id
               WHERE sj.user_id = ?
               ORDER BY sj.saved_at DESC
               LIMIT ? OFFSET ?""",
            (user_id, page_size, offset)
        ).fetchall()

        jobs = []
        for row in rows:
            job_dict = dict(row)
            jobs.append(job_dict)

    return SavedJobsListResponse(
        total=total,
        jobs=jobs
    )


@app.get("/api/saved-jobs/check/{job_id}")
async def check_job_saved(
    job_id: str,
    user: dict = Depends(get_current_user)
):
    """
    Check if a specific job is saved by the user.

    Args:
        job_id: The job ID to check
        user: Authenticated user from token

    Returns:
        Object with is_saved boolean
    """
    user_id = user["user_id"]

    with get_db() as conn:
        existing = conn.execute(
            "SELECT saved_at FROM saved_jobs WHERE user_id = ? AND job_id = ?",
            (user_id, job_id)
        ).fetchone()

    return {
        "is_saved": existing is not None,
        "saved_at": existing["saved_at"] if existing else None
    }


@app.get("/api/saved-jobs/ids")
async def get_saved_job_ids(
    user: dict = Depends(get_current_user)
):
    """
    Get all saved job IDs for the authenticated user.
    Useful for checking multiple jobs at once.

    Args:
        user: Authenticated user from token

    Returns:
        List of saved job IDs
    """
    user_id = user["user_id"]

    with get_db() as conn:
        rows = conn.execute(
            "SELECT job_id FROM saved_jobs WHERE user_id = ?",
            (user_id,)
        ).fetchall()

    return {
        "job_ids": [row["job_id"] for row in rows]
    }


# ============ Google OAuth & Email Endpoints ============

@app.get("/api/auth/google/url")
async def get_google_oauth_url(user: dict = Depends(get_current_user)):
    """
    Get the Google OAuth authorization URL.

    The user should be redirected to this URL to authorize Gmail access.
    After authorization, Google redirects to the callback URL.

    Returns:
        Object with authorization URL
    """
    try:
        from form_filler_poc.services.google_oauth import GoogleOAuthService
        oauth = GoogleOAuthService()
        
        # Check if credentials are configured
        if not oauth.client_id or not oauth.client_secret:
            raise HTTPException(
                status_code=503,
                detail="Google OAuth is not configured. Please set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET environment variables. See GOOGLE_OAUTH_SETUP.md for detailed setup instructions."
            )
        
        auth_url = oauth.get_authorization_url(user_id=user["user_id"])
        return {"url": auth_url}
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/auth/google/callback")
async def google_oauth_callback(
    code: str,
    state: str,
):
    """
    Handle the Google OAuth callback.

    This endpoint is called by Google after the user authorizes.
    It exchanges the code for tokens and stores them.

    Args:
        code: Authorization code from Google
        state: State parameter containing user_id

    Returns:
        Success message or redirects to frontend
    """
    import base64

    try:
        # Decode state to get user_id
        state_data = json.loads(base64.urlsafe_b64decode(state + "==").decode())
        user_id = state_data.get("user_id")

        if not user_id:
            raise HTTPException(status_code=400, detail="Invalid state: missing user_id")

        from form_filler_poc.services.google_oauth import GoogleOAuthService
        oauth = GoogleOAuthService()
        tokens = await oauth.exchange_code(code=code, user_id=user_id)

        return {
            "success": True,
            "message": "Google account connected successfully",
            "scopes": tokens.get("scopes", [])
        }
    except Exception as e:
        logger.error(f"Google OAuth callback failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/auth/google/status")
async def get_google_oauth_status(user: dict = Depends(get_current_user)):
    """
    Check if the user has connected their Google account.

    Returns:
        Object with connected boolean and scopes
    """
    try:
        from form_filler_poc.services.google_oauth import GoogleOAuthService
        oauth = GoogleOAuthService()
        
        # Check if OAuth is configured
        if not oauth.client_id or not oauth.client_secret:
            return {
                "connected": False,
                "scopes": [],
                "configured": False,
                "message": "Google OAuth is not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET. See GOOGLE_OAUTH_SETUP.md"
            }
        
        connected = oauth.has_valid_tokens(user["user_id"])

        return {
            "connected": connected,
            "scopes": ["gmail.readonly"] if connected else [],
            "configured": True
        }
    except Exception as e:
        logger.error(f"Failed to check Google OAuth status: {e}")
        return {
            "connected": False,
            "scopes": [],
            "configured": False,
            "error": str(e)
        }


@app.delete("/api/auth/google")
async def revoke_google_oauth(user: dict = Depends(get_current_user)):
    """
    Revoke and delete Google OAuth tokens for the user.

    Returns:
        Success message
    """
    try:
        from form_filler_poc.services.google_oauth import GoogleOAuthService
        oauth = GoogleOAuthService()
        await oauth.revoke_tokens(user["user_id"])
        return {"success": True, "message": "Google account disconnected"}
    except Exception as e:
        logger.error(f"Failed to revoke Google OAuth: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/emails")
async def get_recent_emails(
    max_results: int = 10,
    query: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """
    Fetch recent emails from the user's Gmail inbox.

    Requires Google OAuth to be connected.

    Args:
        max_results: Maximum number of emails to fetch (default: 10)
        query: Optional Gmail search query (e.g., "from:verify@example.com")

    Returns:
        List of email summaries
    """
    try:
        from form_filler_poc.services.email_reader import EmailReaderService
        reader = EmailReaderService()
        emails = await reader.get_email_summary(
            user_id=user["user_id"],
            max_results=min(max_results, 20)  # Cap at 20
        )
        return {"emails": emails, "count": len(emails)}
    except ValueError as e:
        if "No Google OAuth tokens" in str(e):
            raise HTTPException(
                status_code=403,
                detail="Google account not connected. Please connect your Google account first."
            )
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to fetch emails: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/emails/otp")
async def find_email_otp(
    sender_contains: Optional[str] = None,
    subject_contains: Optional[str] = None,
    otp_length: int = 6,
    user: dict = Depends(get_current_user)
):
    """
    Find an OTP code in recent emails.

    Searches the last 5 emails from the past 30 minutes for OTP patterns.

    Args:
        sender_contains: Filter by sender email containing this string
        subject_contains: Filter by subject containing this string
        otp_length: Expected OTP length (default: 6)

    Returns:
        Object with otp code if found
    """
    try:
        from form_filler_poc.services.email_reader import EmailReaderService
        reader = EmailReaderService()
        otp = await reader.find_otp(
            user_id=user["user_id"],
            sender_contains=sender_contains,
            subject_contains=subject_contains,
            otp_length=otp_length,
        )
        return {"found": otp is not None, "otp": otp}
    except ValueError as e:
        if "No Google OAuth tokens" in str(e):
            raise HTTPException(
                status_code=403,
                detail="Google account not connected. Please connect your Google account first."
            )
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to find OTP: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/emails/verification-link")
async def find_verification_link(
    sender_contains: Optional[str] = None,
    subject_contains: Optional[str] = None,
    link_contains: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """
    Find a verification link in recent emails.

    Searches the last 5 emails from the past 30 minutes for verification links.

    Args:
        sender_contains: Filter by sender email containing this string
        subject_contains: Filter by subject containing this string
        link_contains: Filter links containing this string

    Returns:
        Object with link if found
    """
    try:
        from form_filler_poc.services.email_reader import EmailReaderService
        reader = EmailReaderService()
        link = await reader.find_verification_link(
            user_id=user["user_id"],
            sender_contains=sender_contains,
            subject_contains=subject_contains,
            link_contains=link_contains,
        )
        return {"found": link is not None, "link": link}
    except ValueError as e:
        if "No Google OAuth tokens" in str(e):
            raise HTTPException(
                status_code=403,
                detail="Google account not connected. Please connect your Google account first."
            )
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to find verification link: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ Cold Email Endpoints ============

@app.get("/api/cold-templates", response_model=List[ColdEmailTemplate])
async def get_cold_templates(user: dict = Depends(get_current_user)):
    """Get all cold email templates for the current user."""
    with get_db() as conn:
        cursor = conn.execute(
            """SELECT id, name, subject, body, created_at, updated_at
               FROM cold_email_templates WHERE user_id = ? ORDER BY created_at DESC""",
            (user["user_id"],)
        )
        templates = cursor.fetchall()
        return [
            ColdEmailTemplate(
                id=t[0], name=t[1], subject=t[2], body=t[3],
                created_at=t[4], updated_at=t[5]
            ) for t in templates
        ]


@app.post("/api/cold-templates", response_model=ColdEmailTemplate)
async def create_cold_template(
    template: ColdEmailTemplateCreate,
    user: dict = Depends(get_current_user)
):
    """Create a new cold email template."""
    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO cold_email_templates (user_id, name, subject, body)
               VALUES (?, ?, ?, ?) RETURNING id, created_at, updated_at""",
            (user["user_id"], template.name, template.subject, template.body)
        )
        row = cursor.fetchone()
        conn.commit()
        return ColdEmailTemplate(
            id=row[0], name=template.name, subject=template.subject,
            body=template.body, created_at=row[1], updated_at=row[2]
        )


@app.put("/api/cold-templates/{template_id}", response_model=ColdEmailTemplate)
async def update_cold_template(
    template_id: int,
    template: ColdEmailTemplateUpdate,
    user: dict = Depends(get_current_user)
):
    """Update a cold email template."""
    with get_db() as conn:
        # Check ownership
        cursor = conn.execute(
            "SELECT id FROM cold_email_templates WHERE id = ? AND user_id = ?",
            (template_id, user["user_id"])
        )
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Template not found")

        updates = []
        params = []
        if template.name is not None:
            updates.append("name = ?")
            params.append(template.name)
        if template.subject is not None:
            updates.append("subject = ?")
            params.append(template.subject)
        if template.body is not None:
            updates.append("body = ?")
            params.append(template.body)

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.extend([template_id, user["user_id"]])
            conn.execute(
                f"UPDATE cold_email_templates SET {', '.join(updates)} WHERE id = ? AND user_id = ?",
                params
            )
            conn.commit()

        cursor = conn.execute(
            "SELECT id, name, subject, body, created_at, updated_at FROM cold_email_templates WHERE id = ?",
            (template_id,)
        )
        t = cursor.fetchone()
        return ColdEmailTemplate(
            id=t[0], name=t[1], subject=t[2], body=t[3],
            created_at=t[4], updated_at=t[5]
        )


@app.delete("/api/cold-templates/{template_id}")
async def delete_cold_template(
    template_id: int,
    user: dict = Depends(get_current_user)
):
    """Delete a cold email template."""
    with get_db() as conn:
        cursor = conn.execute(
            "DELETE FROM cold_email_templates WHERE id = ? AND user_id = ?",
            (template_id, user["user_id"])
        )
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Template not found")
        return {"message": "Template deleted"}


@app.get("/api/cold-contacts", response_model=List[ColdEmailContact])
async def get_cold_contacts(user: dict = Depends(get_current_user)):
    """Get all cold email contacts for the current user."""
    with get_db() as conn:
        cursor = conn.execute(
            """SELECT id, name, company, sector, email, created_at
               FROM cold_email_contacts WHERE user_id = ? ORDER BY created_at DESC""",
            (user["user_id"],)
        )
        contacts = cursor.fetchall()
        return [
            ColdEmailContact(
                id=c[0], name=c[1], company=c[2], sector=c[3],
                email=c[4], created_at=c[5]
            ) for c in contacts
        ]


@app.post("/api/cold-contacts", response_model=ColdEmailContact)
async def create_cold_contact(
    contact: ColdEmailContactCreate,
    user: dict = Depends(get_current_user)
):
    """Create a new cold email contact."""
    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO cold_email_contacts (user_id, name, company, sector, email)
               VALUES (?, ?, ?, ?, ?) RETURNING id, created_at""",
            (user["user_id"], contact.name, contact.company, contact.sector, contact.email)
        )
        row = cursor.fetchone()
        conn.commit()
        return ColdEmailContact(
            id=row[0], name=contact.name, company=contact.company,
            sector=contact.sector, email=contact.email, created_at=row[1]
        )


@app.post("/api/cold-contacts/bulk", response_model=List[ColdEmailContact])
async def bulk_create_cold_contacts(
    contacts: List[ColdEmailContactCreate],
    user: dict = Depends(get_current_user)
):
    """Bulk create cold email contacts."""
    created = []
    with get_db() as conn:
        for contact in contacts:
            cursor = conn.execute(
                """INSERT INTO cold_email_contacts (user_id, name, company, sector, email)
                   VALUES (?, ?, ?, ?, ?) RETURNING id, created_at""",
                (user["user_id"], contact.name, contact.company, contact.sector, contact.email)
            )
            row = cursor.fetchone()
            created.append(ColdEmailContact(
                id=row[0], name=contact.name, company=contact.company,
                sector=contact.sector, email=contact.email, created_at=row[1]
            ))
        conn.commit()
    return created


@app.delete("/api/cold-contacts/{contact_id}")
async def delete_cold_contact(
    contact_id: int,
    user: dict = Depends(get_current_user)
):
    """Delete a cold email contact."""
    with get_db() as conn:
        cursor = conn.execute(
            "DELETE FROM cold_email_contacts WHERE id = ? AND user_id = ?",
            (contact_id, user["user_id"])
        )
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Contact not found")
        return {"message": "Contact deleted"}


@app.post("/api/cold-emails/send")
async def send_cold_emails(
    request: SendColdEmailRequest,
    user: dict = Depends(get_current_user)
):
    """
    Send cold emails to selected contacts using a template.
    This logs the sends - actual email sending would require SMTP/nodemailer integration.
    """
    with get_db() as conn:
        # Get template
        cursor = conn.execute(
            "SELECT id, name, subject, body FROM cold_email_templates WHERE id = ? AND user_id = ?",
            (request.template_id, user["user_id"])
        )
        template = cursor.fetchone()
        if not template:
            raise HTTPException(status_code=404, detail="Template not found")

        # Get contacts
        placeholders = ",".join("?" * len(request.contact_ids))
        cursor = conn.execute(
            f"SELECT id, name, email FROM cold_email_contacts WHERE id IN ({placeholders}) AND user_id = ?",
            (*request.contact_ids, user["user_id"])
        )
        contacts = cursor.fetchall()

        if len(contacts) != len(request.contact_ids):
            raise HTTPException(status_code=404, detail="Some contacts not found")

        # Log each email send
        sent_count = 0
        for contact in contacts:
            conn.execute(
                """INSERT INTO cold_email_logs (user_id, contact_id, template_id, status)
                   VALUES (?, ?, ?, ?)""",
                (user["user_id"], contact[0], request.template_id, "sent")
            )
            sent_count += 1
        conn.commit()

        return {
            "message": f"Logged {sent_count} email(s) for sending",
            "sent_count": sent_count,
            "template_name": template[1],
            "contacts": [{"id": c[0], "name": c[1], "email": c[2]} for c in contacts]
        }


@app.get("/api/cold-emails/stats")
async def get_cold_email_stats(user: dict = Depends(get_current_user)):
    """Get cold email statistics for the current user."""
    with get_db() as conn:
        cursor = conn.execute(
            "SELECT COUNT(*) FROM cold_email_logs WHERE user_id = ?",
            (user["user_id"],)
        )
        total_sent = cursor.fetchone()[0]

        cursor = conn.execute(
            "SELECT COUNT(*) FROM cold_email_templates WHERE user_id = ?",
            (user["user_id"],)
        )
        total_templates = cursor.fetchone()[0]

        cursor = conn.execute(
            "SELECT COUNT(*) FROM cold_email_contacts WHERE user_id = ?",
            (user["user_id"],)
        )
        total_contacts = cursor.fetchone()[0]

        return {
            "emails_sent": total_sent,
            "templates_count": total_templates,
            "contacts_count": total_contacts
        }


# ============ Founders Endpoints ============

@app.get("/api/founders", response_model=List[Founder])
async def get_founders(
    page: int = 1,
    page_size: int = 50,
    sector: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """
    Get founders from the database for cold email outreach.
    Founders are shared across all users (not user-specific).
    """
    offset = (page - 1) * page_size

    with get_db() as conn:
        # Build query with optional sector filter
        base_query = """
            SELECT id, name, email, company, sector, linkedin_url, funding_stage, location, created_at
            FROM founders
        """
        params = []

        if sector:
            base_query += " WHERE sector LIKE ?"
            params.append(f"%{sector}%")

        base_query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([page_size, offset])

        cursor = conn.execute(base_query, params)
        rows = cursor.fetchall()

        return [
            Founder(
                id=row[0],
                name=row[1],
                email=row[2],
                company=row[3],
                sector=row[4],
                linkedin_url=row[5],
                funding_stage=row[6],
                location=row[7],
                created_at=row[8]
            ) for row in rows
        ]


@app.get("/api/founders/count")
async def get_founders_count(user: dict = Depends(get_current_user)):
    """Get total count of founders in the database."""
    with get_db() as conn:
        cursor = conn.execute("SELECT COUNT(*) FROM founders")
        count = cursor.fetchone()[0]
        return {"count": count}


class SendFounderEmailRequest(BaseModel):
    """Request to send cold emails to founders."""
    founder_ids: List[int]
    template_id: int


@app.post("/api/cold-emails/send-to-founders")
async def send_cold_emails_to_founders(
    request: SendFounderEmailRequest,
    user: dict = Depends(get_current_user)
):
    """
    Send cold emails to selected founders using a template.
    This logs the sends - actual email sending would require SMTP integration.
    """
    with get_db() as conn:
        # Get template
        cursor = conn.execute(
            "SELECT id, name, subject, body FROM cold_email_templates WHERE id = ? AND user_id = ?",
            (request.template_id, user["user_id"])
        )
        template = cursor.fetchone()
        if not template:
            raise HTTPException(status_code=404, detail="Template not found")

        # Get founders
        placeholders = ",".join("?" * len(request.founder_ids))
        cursor = conn.execute(
            f"SELECT id, name, email FROM founders WHERE id IN ({placeholders})",
            request.founder_ids
        )
        founders = cursor.fetchall()

        if len(founders) != len(request.founder_ids):
            raise HTTPException(status_code=404, detail="Some founders not found")

        # Log each email send (using negative IDs to distinguish from contacts, or we can create a separate log table)
        # For simplicity, we'll just log with the founder_id as contact_id
        sent_count = 0
        for founder in founders:
            conn.execute(
                """INSERT INTO cold_email_logs (user_id, contact_id, template_id, status)
                   VALUES (?, ?, ?, ?)""",
                (user["user_id"], founder[0], request.template_id, "sent")
            )
            sent_count += 1
        conn.commit()

        return {
            "message": f"Logged {sent_count} email(s) for sending",
            "sent_count": sent_count,
            "template_name": template[1],
            "founders": [{"id": f[0], "name": f[1], "email": f[2]} for f in founders]
        }


# ============ CLI Entry Point ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

