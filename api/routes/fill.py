from __future__ import annotations
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, BackgroundTasks

from db.client import get_client
from db.models import FillRequest, FillResponse
from orchestrator.orchestrator import orchestrate
from runner.form_runner import run as run_form

router = APIRouter()


def _update_run(run_id: str, status: str, result: dict, screenshot_url: str | None = None):
    db = get_client()
    db.table("fill_runs").update(
        {
            "status": status,
            "result": result,
            "screenshot_url": screenshot_url,
        }
    ).eq("id", run_id).execute()


def _do_fill(run_id: str, url: str, profile_id: str, job_description: str | None):
    """Background task: orchestrate + run."""
    _update_run(run_id, "running", {})

    try:
        # Orchestrate: Claude fetches data via tool calls
        orch = orchestrate(url, profile_id, job_description)

        if orch.get("error"):
            _update_run(run_id, "failed", {"error": orch["error"]})
            return

        # Run Playwright script
        result = run_form(
            script_code=orch["script_code"],
            filled_data=orch["filled_data"],
            job_url=url,
        )

        status = "completed" if result["success"] else "failed"
        _update_run(
            run_id,
            status,
            {
                "filled_fields": result.get("filled_fields", {}),
                "error": result.get("error"),
            },
            screenshot_url=result.get("screenshot_path"),
        )

    except Exception as exc:
        _update_run(run_id, "failed", {"error": str(exc)})


@router.post("/fill", response_model=FillResponse)
async def fill_form(body: FillRequest, background_tasks: BackgroundTasks):
    """
    Trigger an automated form fill.

    The job runs in the background. Poll GET /fill/{run_id} for status.
    """
    from orchestrator.orchestrator import detect_platform

    platform = detect_platform(body.url)
    if not platform:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot detect ATS platform from URL: {body.url}. Supported: greenhouse, workday, lever",
        )

    # Create fill_run record
    db = get_client()
    run_id = str(uuid.uuid4())
    db.table("fill_runs").insert(
        {
            "id": run_id,
            "profile_id": body.profile_id,
            "platform": platform,
            "job_url": body.url,
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
    ).execute()

    background_tasks.add_task(
        _do_fill, run_id, body.url, body.profile_id, body.job_description
    )

    return FillResponse(
        run_id=run_id,
        status="pending",
        platform=platform,
    )


@router.get("/fill/{run_id}", response_model=FillResponse)
async def get_fill_status(run_id: str):
    """Poll the status of a fill run."""
    db = get_client()
    result = (
        db.table("fill_runs")
        .select("*")
        .eq("id", run_id)
        .single()
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

    row = result.data
    return FillResponse(
        run_id=row["id"],
        status=row["status"],
        platform=row["platform"],
        screenshot_url=row.get("screenshot_url"),
        filled_fields=row.get("result", {}).get("filled_fields", {}),
        error=row.get("result", {}).get("error"),
    )
