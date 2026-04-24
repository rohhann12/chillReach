from __future__ import annotations
from fastapi import APIRouter, HTTPException, BackgroundTasks

from db.client import get_client
from db.models import GenerateScriptRequest
from generator.script_generator import generate_and_store

router = APIRouter()


def _do_generate(platform: str, sample_url: str, url_pattern: str | None):
    try:
        generate_and_store(platform, sample_url, url_pattern)
    except Exception as exc:
        print(f"[scripts] Generation failed for {platform}: {exc}")


@router.post("/scripts/generate")
async def generate_script(body: GenerateScriptRequest, background_tasks: BackgroundTasks):
    """
    Trigger browser-use to explore a sample form URL and generate a
    reusable Playwright script for the given platform.

    This runs in the background (takes 1-3 minutes). Check GET /scripts
    to see when the script appears.
    """
    supported = {"greenhouse", "workday", "lever"}
    if body.platform not in supported:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported platform '{body.platform}'. Supported: {supported}",
        )

    background_tasks.add_task(
        _do_generate, body.platform, body.sample_url, body.url_pattern
    )

    return {
        "message": f"Script generation started for platform='{body.platform}'",
        "platform": body.platform,
        "sample_url": body.sample_url,
        "status": "generating",
    }


@router.get("/scripts")
async def list_scripts():
    """List all registered Playwright scripts."""
    db = get_client()
    result = (
        db.table("form_scripts")
        .select("id,platform,url_pattern,version,created_at,updated_at,field_map")
        .execute()
    )
    return {"scripts": result.data or []}


@router.get("/scripts/{platform}")
async def get_script(platform: str):
    """Get the script and field_map for a specific platform."""
    db = get_client()
    result = (
        db.table("form_scripts")
        .select("*")
        .eq("platform", platform)
        .single()
        .execute()
    )
    if not result.data:
        raise HTTPException(
            status_code=404,
            detail=f"No script found for platform '{platform}'. Run POST /scripts/generate first.",
        )
    return result.data
