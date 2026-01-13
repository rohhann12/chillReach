"""
Form Filler API - REST endpoints for browser-based form filling.

Endpoints:
- POST /users/{user_id}/profile - Add/update user profile
- GET /users/{user_id}/profile - Get user profile
- POST /fill-form - Submit form filling job (async)
- GET /jobs/{job_id} - Check job status
- GET /jobs/{job_id}/result - Get job result

Run: uvicorn form_filler_poc.api:app --port 8001
"""

import os
import uuid
import asyncio
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Form Filler API",
    description="Automated form filling with AI-powered browser automation",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory job store (use Redis in production)
jobs_store: Dict[str, dict] = {}


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class UserProfile(BaseModel):
    """User profile data for form filling."""
    email: Optional[str] = None
    full_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    country: Optional[str] = None
    company: Optional[str] = None
    job_title: Optional[str] = None
    # Allow arbitrary additional fields
    extra_fields: Dict[str, str] = Field(default_factory=dict)


class FormFillRequest(BaseModel):
    """Request to fill a form."""
    user_id: str
    url: str
    instructions: Optional[str] = None  # Additional instructions for the agent
    headless: bool = True  # Run browser in headless mode
    timeout_seconds: int = 120


class FormFillResponse(BaseModel):
    """Response for form fill request."""
    job_id: str
    status: JobStatus
    message: str


class JobResult(BaseModel):
    """Result of a form filling job."""
    job_id: str
    status: JobStatus
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    url: str
    user_id: str
    fields_filled: List[str] = Field(default_factory=list)
    screenshot_url: Optional[str] = None
    error: Optional[str] = None


# Initialize memory store
_memory_store = None

def get_memory_store():
    global _memory_store
    if _memory_store is None:
        from form_filler_poc.user_memory import UserMemoryStore
        _memory_store = UserMemoryStore(persist_directory="./data/chromadb")
    return _memory_store


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "form-filler"}


# ============ User Profile Endpoints ============

@app.post("/users/{user_id}/profile")
async def create_or_update_profile(user_id: str, profile: UserProfile):
    """Add or update a user's profile data."""
    memory = get_memory_store()
    
    # Convert to dict, merging extra_fields
    profile_data = profile.model_dump(exclude={"extra_fields"}, exclude_none=True)
    profile_data.update(profile.extra_fields)
    
    memory.add_user_profile(user_id, profile_data)
    
    return {"success": True, "user_id": user_id, "fields_stored": list(profile_data.keys())}


@app.get("/users/{user_id}/profile")
async def get_profile(user_id: str):
    """Get a user's stored profile data."""
    memory = get_memory_store()
    
    # Query for user's data
    results = memory.query(user_id, "all user information", k=20)
    
    if not results:
        raise HTTPException(status_code=404, detail=f"No profile found for user {user_id}")
    
    # Reconstruct profile from stored key-value pairs
    profile = {}
    for text, meta in results:
        if "key" in meta and "value" in meta:
            profile[meta["key"]] = meta["value"]
    
    return {"user_id": user_id, "profile": profile}


@app.delete("/users/{user_id}/profile")
async def delete_profile(user_id: str):
    """Delete a user's profile data."""
    memory = get_memory_store()
    memory.clear_user_data(user_id)
    return {"success": True, "user_id": user_id, "message": "Profile deleted"}


# ============ Form Filling Endpoints ============

@app.post("/fill-form", response_model=FormFillResponse)
async def submit_form_fill(request: FormFillRequest, background_tasks: BackgroundTasks):
    """Submit a form filling job."""
    job_id = str(uuid.uuid4())
    
    # Store job
    jobs_store[job_id] = {
        "job_id": job_id,
        "status": JobStatus.QUEUED,
        "user_id": request.user_id,
        "url": request.url,
        "created_at": datetime.utcnow(),
        "started_at": None,
        "completed_at": None,
        "fields_filled": [],
        "error": None,
    }
    
    # Queue the job
    background_tasks.add_task(run_form_fill_job, job_id, request)
    
    return FormFillResponse(
        job_id=job_id,
        status=JobStatus.QUEUED,
        message=f"Job queued. Poll GET /jobs/{job_id} for status.",
    )


@app.get("/jobs/{job_id}", response_model=JobResult)
async def get_job_status(job_id: str):
    """Get the status of a form filling job."""
    if job_id not in jobs_store:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    
    job = jobs_store[job_id]
    return JobResult(**job)


@app.get("/jobs")
async def list_jobs(limit: int = 10):
    """List recent jobs."""
    jobs = sorted(jobs_store.values(), key=lambda x: x.get("created_at", datetime.min), reverse=True)
    return {"jobs": jobs[:limit]}


# ============ Background Task ============

async def run_form_fill_job(job_id: str, request: FormFillRequest):
    """Background task to run form filling."""
    jobs_store[job_id]["status"] = JobStatus.RUNNING
    jobs_store[job_id]["started_at"] = datetime.utcnow()

    try:
        from browser_use import Agent, Browser, BrowserConfig
        from langchain_openai import ChatOpenAI
        from form_filler_poc.browser_tools import create_form_filler_controller

        memory = get_memory_store()

        # Create browser in headless mode
        browser = Browser(config=BrowserConfig(headless=request.headless))

        # Create controller with form-filling tools
        controller = create_form_filler_controller(memory, request.user_id)

        # Build task
        task = f"""
        Go to {request.url} and fill out the form using the user's stored information.
        Use get_fill_value tool to look up values for each field.
        {request.instructions or ''}
        After filling, submit the form if there's a submit button.
        """

        # Create and run agent
        llm = ChatOpenAI(model="gpt-4o")
        agent = Agent(
            task=task,
            llm=llm,
            browser=browser,
            controller=controller,
        )

        result = await agent.run()

        # Update job result
        jobs_store[job_id]["status"] = JobStatus.COMPLETED
        jobs_store[job_id]["completed_at"] = datetime.utcnow()
        jobs_store[job_id]["fields_filled"] = result.extracted_content() if result else []

        await browser.close()

    except Exception as e:
        logger.exception(f"Job {job_id} failed: {e}")
        jobs_store[job_id]["status"] = JobStatus.FAILED
        jobs_store[job_id]["error"] = str(e)
        jobs_store[job_id]["completed_at"] = datetime.utcnow()


# ============ CLI Entry Point ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

