from __future__ import annotations
from fastapi import APIRouter, HTTPException

from db.client import get_client
from db.models import ProfileCreate, Profile

router = APIRouter()


@router.post("/profiles", response_model=dict)
async def create_profile(body: ProfileCreate):
    """Create a new applicant profile."""
    db = get_client()
    result = (
        db.table("profiles")
        .insert(body.model_dump())
        .execute()
    )
    return result.data[0]


@router.get("/profiles")
async def list_profiles():
    """List all profiles (id + name + email)."""
    db = get_client()
    result = db.table("profiles").select("id,name,email,created_at").execute()
    return {"profiles": result.data or []}


@router.get("/profiles/{profile_id}")
async def get_profile(profile_id: str):
    """Get full profile by ID."""
    db = get_client()
    result = (
        db.table("profiles")
        .select("*")
        .eq("id", profile_id)
        .single()
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail=f"Profile {profile_id} not found")
    return result.data


@router.patch("/profiles/{profile_id}")
async def update_profile(profile_id: str, body: dict):
    """Partial update a profile (e.g. update work_experience or projects array)."""
    db = get_client()
    result = (
        db.table("profiles")
        .update(body)
        .eq("id", profile_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail=f"Profile {profile_id} not found")
    return result.data[0]
