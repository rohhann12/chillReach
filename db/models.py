from __future__ import annotations
from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, UUID4


# ── Work experience entry (stored as JSONB array element in profiles) ──────────
class WorkExperienceEntry(BaseModel):
    company: str
    title: str
    start_date: str        # e.g. "2022-06"
    end_date: Optional[str] = None   # None means current role
    duration: Optional[str] = None   # e.g. "2 years 3 months"
    description: str
    technologies: list[str] = []


# ── Project entry (stored as JSONB array element in profiles) ──────────────────
class ProjectEntry(BaseModel):
    name: str
    description: str
    url: Optional[str] = None
    technologies: list[str] = []
    duration: Optional[str] = None   # e.g. "Jan 2025 – Present"


# ── Profiles ───────────────────────────────────────────────────────────────────
class ProfileCreate(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    location_city: Optional[str] = None
    location_state: Optional[str] = None
    location_country: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    work_authorization: str = "citizen"
    work_experience: list[WorkExperienceEntry] = []
    projects: list[ProjectEntry] = []


class Profile(ProfileCreate):
    id: UUID4
    created_at: datetime


# ── Education ──────────────────────────────────────────────────────────────────
class EducationCreate(BaseModel):
    profile_id: UUID4
    institution: str
    degree: str
    field: Optional[str] = None
    start_year: Optional[int] = None
    end_year: Optional[int] = None
    gpa: Optional[float] = None


class Education(EducationCreate):
    id: UUID4


# ── Skills ─────────────────────────────────────────────────────────────────────
class SkillCreate(BaseModel):
    profile_id: UUID4
    name: str
    category: str = "language"    # language | framework | tool | soft
    years_experience: Optional[int] = None


class Skill(SkillCreate):
    id: UUID4


# ── Achievements ───────────────────────────────────────────────────────────────
class AchievementCreate(BaseModel):
    profile_id: UUID4
    title: str
    issuer: Optional[str] = None
    issued_date: Optional[date] = None
    description: Optional[str] = None


class Achievement(AchievementCreate):
    id: UUID4


# ── Form scripts ───────────────────────────────────────────────────────────────
class FormScript(BaseModel):
    id: UUID4
    platform: str
    url_pattern: str
    script_code: str
    field_map: dict
    version: int
    created_at: datetime
    updated_at: datetime


# ── Fill runs ──────────────────────────────────────────────────────────────────
class FillRunCreate(BaseModel):
    profile_id: Optional[UUID4] = None
    platform: str
    job_url: str


class FillRun(FillRunCreate):
    id: UUID4
    status: str
    result: dict = {}
    screenshot_url: Optional[str] = None
    created_at: datetime


# ── API request/response models ────────────────────────────────────────────────
class FillRequest(BaseModel):
    url: str
    profile_id: str
    job_description: Optional[str] = None


class FillResponse(BaseModel):
    run_id: str
    status: str
    platform: str
    screenshot_url: Optional[str] = None
    filled_fields: dict = {}
    error: Optional[str] = None


class GenerateScriptRequest(BaseModel):
    platform: str         # greenhouse | workday | lever
    sample_url: str
    url_pattern: Optional[str] = None   # auto-inferred if not provided
