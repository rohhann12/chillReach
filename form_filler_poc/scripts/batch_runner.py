"""
Batch Form Runner - Process multiple forms from the job queue.

Features:
- Pulls jobs from SQLite queue
- Runs form filling with success detection
- Updates job status with confirmation detection
- Structured logging per job
"""

import asyncio
import logging
import os
import re
from pathlib import Path
from typing import Optional, Dict, Any
from dotenv import load_dotenv

from form_filler_poc.jobs.job_tracker import JobTracker, JobStatus
from form_filler_poc.logging_config import setup_logging, JobLogger
from form_filler_poc.services.user_memory import UserMemoryStore

# Load environment
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

logger = logging.getLogger(__name__)

# Patterns that indicate successful form submission
SUCCESS_PATTERNS = [
    r"thank\s*you",
    r"thanks\s+for",
    r"successfully\s+submitted",
    r"submission\s+received",
    r"application\s+submitted",
    r"form\s+submitted",
    r"we('ve|\s+have)\s+received",
    r"confirmation",
    r"your\s+response\s+has\s+been\s+recorded",
]


def detect_success_page(page_text: str) -> bool:
    """Check if page content indicates successful submission."""
    text_lower = page_text.lower()
    for pattern in SUCCESS_PATTERNS:
        if re.search(pattern, text_lower):
            return True
    return False


async def fill_form_with_tracking(
    job_id: str,
    user_id: str,
    form_url: str,
    user_profile: Dict[str, Any],
    tracker: JobTracker,
    headless: bool = True
    ) -> bool:
    """Fill a form with full status tracking and success detection.

    Uses IntegratedFormFiller which combines browser-use with multi-agent
    workflow.

    Returns True if confirmation page was detected, False otherwise.
    """
    from form_filler_poc.services.integrated_form_filler import IntegratedFormFiller

    # Update status to running
    tracker.update_status(job_id, JobStatus.RUNNING)
    tracker.append_log(job_id, f"Starting form fill: {form_url}")

    with JobLogger(job_id, user_id, form_url):
        try:
            # Get model from env
            model = os.getenv("DEFAULT_MODEL", "gemini-2.0-flash")

            # Create integrated form filler
            filler = IntegratedFormFiller(
                user_id=user_id,
                user_profile=user_profile,
                use_cloud=True,
                model=model,
            )

            logger.info(f"Starting IntegratedFormFiller for job {job_id}")

            # Run form fill
            result = await filler.fill_form(
                url=form_url,
                max_steps=50,
                headless=headless,
            )

            steps = result.get("steps", 0)
            filled_fields = result.get("filled_fields", [])
            confirmation_detected = result.get("success", False)
            error = result.get("error")

            tracker.append_log(job_id, f"Completed {steps} steps, filled {len(filled_fields)} fields")

            # Set final status based on result
            if confirmation_detected:
                tracker.update_status(
                    job_id, JobStatus.SUCCESS,
                    confirmation_detected=True,
                    steps_completed=steps
                )
                logger.info(f"✅ Job {job_id} SUCCESS - confirmation detected")
            elif error:
                tracker.update_status(
                    job_id, JobStatus.FAILED,
                    error_message=error
                )
                logger.error(f"❌ Job {job_id} FAILED: {error}")
            else:
                tracker.update_status(
                    job_id, JobStatus.PARTIAL,
                    confirmation_detected=False,
                    steps_completed=steps,
                    error_message="Form filled but no confirmation page detected"
                )
                logger.warning(f"⚠️ Job {job_id} PARTIAL - no confirmation detected")

            return confirmation_detected

        except Exception as e:
            error_msg = str(e)
            tracker.update_status(job_id, JobStatus.FAILED, error_message=error_msg)
            tracker.append_log(job_id, f"ERROR: {error_msg}")
            logger.error(f"❌ Job {job_id} FAILED: {error_msg}")
            return False


async def process_queue(
    tracker: JobTracker,
    memory_store: UserMemoryStore,
    batch_size: int = 5,
    continuous: bool = False,
    headless: bool = True
):
    """Process pending jobs from the queue."""
    while True:
        pending = tracker.get_pending_jobs(limit=batch_size)

        if not pending:
            if continuous:
                logger.info("No pending jobs, waiting...")
                await asyncio.sleep(30)
                continue
            else:
                logger.info("No pending jobs, exiting")
                break

        for job in pending:
            # Get sectioned data (not flattened, IntegratedFormFiller handles it)
            user_data = memory_store.get_all_user_data(job["user_id"])

            await fill_form_with_tracking(
                job_id=job["job_id"],
                user_id=job["user_id"],
                form_url=job["form_url"],
                user_profile=user_data,  # Pass sectioned data
                tracker=tracker,
                headless=headless
            )

        if not continuous:
            break


async def run_batch_processor(continuous: bool = False, headless: bool = True):
    """Main entry point for batch processing."""
    from form_filler_poc.logging_config import setup_logging

    setup_logging(level="INFO", log_dir="data/logs", json_output=True)

    logger.info("="*50)
    logger.info("Form Filler Batch Processor Started")
    logger.info(f"Mode: {'Continuous' if continuous else 'Single batch'}")
    logger.info(f"Headless: {headless}")
    logger.info("="*50)

    tracker = JobTracker()
    memory_store = UserMemoryStore(use_cloud=True)

    await process_queue(
        tracker=tracker,
        memory_store=memory_store,
        batch_size=5,
        continuous=continuous,
        headless=headless
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Form Filler Batch Processor")
    parser.add_argument(
        "--continuous", "-c",
        action="store_true",
        help="Run continuously, polling for new jobs"
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        default=True,
        help="Run browser in headless mode (default: True)"
    )
    parser.add_argument(
        "--no-headless",
        action="store_true",
        help="Run browser with visible UI"
    )

    args = parser.parse_args()
    headless = not args.no_headless

    asyncio.run(run_batch_processor(continuous=args.continuous, headless=headless))
