"""
Background worker for processing job applications from Redis queue.

Consumes jobs from Redis queue and triggers auto-apply tool.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, Any, Optional

from .redis_queue import RedisJobQueue

logger = logging.getLogger(__name__)


class JobApplicationWorker:
    """
    Background worker that processes job applications.
    
    Continuously polls Redis queue for jobs and processes them.
    """
    
    def __init__(self, redis_queue: RedisJobQueue):
        """
        Initialize worker.
        
        Args:
            redis_queue: RedisJobQueue instance
        """
        self.redis_queue = redis_queue
        self.running = False
        self.max_concurrent = 3  # Process up to 3 jobs simultaneously
        self.active_tasks = set()
        self.poll_interval = 5  # Check for new jobs every 5 seconds
        self.snapshot_interval = 300  # Take snapshot every 5 minutes
        self.last_snapshot = datetime.utcnow()
        
        logger.info(f"[Worker] Initialized with max_concurrent={self.max_concurrent}")
    
    
    async def start(self):
        """
        Start the worker loop.
        
        Continuously processes jobs from Redis queue until stopped.
        """
        self.running = True
        logger.info("[Worker] Starting job application worker...")
        
        while self.running:
            try:
                # Periodic snapshot
                await self._maybe_take_snapshot()
                
                # Clean up completed tasks
                self._cleanup_completed_tasks()
                
                # Check available slots
                available_slots = self.max_concurrent - len(self.active_tasks)
                
                if available_slots <= 0:
                    logger.info("[Worker] All slots busy, waiting...")
                    await asyncio.sleep(self.poll_interval)
                    continue

                # Get next job from Redis
                job_item = await self.redis_queue.get_next_job()

                if not job_item:
                    await asyncio.sleep(self.poll_interval)
                    continue

                # Log job popped from queue
                logger.info("=" * 60)
                logger.info(f"[Worker] 📥 JOB POPPED FROM REDIS QUEUE")
                logger.info(f"[Worker]    Job ID: {job_item['job_id']}")
                logger.info(f"[Worker]    User ID: {job_item['user_id']}")
                logger.info(f"[Worker]    Status: {job_item.get('status', 'unknown')}")
                logger.info(f"[Worker]    Retry Count: {job_item.get('retry_count', '0')}")
                logger.info("=" * 60)

                # Start processing job
                task = asyncio.create_task(self._process_job(job_item))
                self.active_tasks.add(task)

                logger.info(f"[Worker] 🚀 STARTING FORM FILL for user {job_item['user_id']} (active tasks: {len(self.active_tasks)}/{self.max_concurrent})")
                
            except Exception as e:
                logger.error(f"[Worker] Error in main loop: {e}")
                logger.exception(e)
                await asyncio.sleep(self.poll_interval)
        
        logger.info("[Worker] Worker stopped")
    
    
    def stop(self):
        """Stop the worker"""
        logger.info("[Worker] Stop signal received")
        self.running = False
    
    
    async def _maybe_take_snapshot(self):
        """Take periodic Redis snapshot"""
        now = datetime.utcnow()
        elapsed = (now - self.last_snapshot).total_seconds()
        
        if elapsed >= self.snapshot_interval:
            await self.redis_queue.take_snapshot()
            self.last_snapshot = now
    
    
    def _cleanup_completed_tasks(self):
        """Remove completed tasks from active set"""
        completed = {task for task in self.active_tasks if task.done()}
        if completed:
            logger.debug(f"[Worker] Cleaning up {len(completed)} completed tasks")
        self.active_tasks -= completed
    
    
    async def _process_job(self, job_item: Dict[str, Any]):
        """
        Process a single job application.
        
        Args:
            job_item: Job data from Redis queue
        """
        user_id = job_item['user_id']
        job_id = job_item['job_id']
        
        logger.info("=" * 60)
        logger.info(f"[Worker] 📋 PROCESSING JOB")
        logger.info(f"[Worker]    Job ID: {job_id}")
        logger.info(f"[Worker]    User ID: {user_id}")
        logger.info("=" * 60)

        try:
            # Import here to avoid circular imports
            from form_filler_poc.auto_apply import run_auto_apply_tool
            from form_filler_poc.api import get_memory_store, get_db
            import json

            # Step 1: Get user profile from ChromaDB
            logger.info("-" * 40)
            logger.info(f"[Worker] 🔍 FETCHING USER DATA FROM CHROMADB")
            logger.info(f"[Worker]    User ID: {user_id}")
            logger.info(f"[Worker]    Action: Querying vectorized user profile...")
            memory = get_memory_store()
            user_profile = memory.get_all_user_data(user_id)

            if not user_profile or all(not v for v in user_profile.values()):
                logger.error(f"[Worker] ❌ ChromaDB Query Failed - No profile found for user {user_id}")
                raise Exception("User profile not found in ChromaDB")

            # Log detailed profile info from ChromaDB
            total_fields = sum(len(section_data) for section_data in user_profile.values())
            logger.info(f"[Worker] ✅ CHROMADB FETCH SUCCESS")
            logger.info(f"[Worker]    Sections retrieved: {list(user_profile.keys())}")
            logger.info(f"[Worker]    Total fields: {total_fields}")
            for section_name, section_data in user_profile.items():
                logger.info(f"[Worker]    - {section_name}: {len(section_data)} fields")
            logger.info("-" * 40)

            # Step 2: Get job details from database
            logger.info(f"[Worker] Fetching job details for job {job_id}")
            with get_db() as conn:
                job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()

            if not job:
                raise Exception(f"Job {job_id} not found in database")

            job_dict = dict(job)
            apply_url = job_dict.get('applyUrl')
            company_name = job_dict.get('companyName', 'Unknown')
            job_title = job_dict.get('title', 'Unknown Position')

            # Step 2.5: Insert/update job in form_filling_jobs table for tracking
            logger.info(f"[Worker] 📝 Recording job in form_filling_jobs table...")
            with get_db() as conn:
                # Check if already exists
                existing = conn.execute(
                    "SELECT job_id FROM form_filling_jobs WHERE job_id = ? AND user_id = ?",
                    (job_id, user_id)
                ).fetchone()

                if existing:
                    # Update status to in_progress
                    conn.execute(
                        """UPDATE form_filling_jobs
                           SET status = 'in_progress', started_at = datetime('now')
                           WHERE job_id = ? AND user_id = ?""",
                        (job_id, user_id)
                    )
                else:
                    # Insert new record
                    conn.execute(
                        """INSERT INTO form_filling_jobs
                           (job_id, user_id, form_url, company, job_title, status, started_at)
                           VALUES (?, ?, ?, ?, ?, 'in_progress', datetime('now'))""",
                        (job_id, user_id, apply_url, company_name, job_title)
                    )
                conn.commit()
            logger.info(f"[Worker] ✅ Job recorded in form_filling_jobs")
            
            if not apply_url:
                raise Exception("Job has no application URL")
            
            logger.info(f"[Worker]    Company: {company_name}")
            logger.info(f"[Worker]    Apply URL: {apply_url}")
            logger.info("-" * 40)

            # Step 3: Call auto-apply tool
            logger.info("-" * 40)
            logger.info(f"[Worker] 🤖 STEP 3: CALLING AUTO-APPLY TOOL")
            logger.info(f"[Worker]    Job ID: {job_id}")
            logger.info(f"[Worker]    User ID: {user_id}")
            logger.info(f"[Worker]    Apply URL: {apply_url}")
            logger.info(f"[Worker]    Company: {company_name}")
            logger.info(f"[Worker]    Action: Starting browser automation (VISIBLE MODE)...")
            logger.info(f"[Worker]    📺 Browser will open in VISIBLE mode so you can watch!")
            logger.info("-" * 40)

            result = await run_auto_apply_tool(
                user_id=user_id,
                job_id=job_id,
                apply_url=apply_url,
                user_profile=user_profile,
                job_details=job_dict,
                headless=False,  # Always use visible mode for monitoring
                max_steps=100
            )

            logger.info(f"[Worker] ✅ TOOL CALL COMPLETED")
            logger.info(f"[Worker]    Result: {result}")
            logger.info("-" * 40)

            # Step 4: Update form_filling_jobs with results
            logger.info(f"[Worker] 📝 Updating form_filling_jobs with results...")
            status = "completed" if result.get('success') else "failed"
            filled_fields = result.get('filled_fields', [])
            with get_db() as conn:
                conn.execute(
                    """UPDATE form_filling_jobs
                       SET status = ?,
                           completed_at = datetime('now'),
                           confirmation_detected = ?,
                           fields_filled = ?,
                           error_message = ?
                       WHERE job_id = ? AND user_id = ?""",
                    (
                        status,
                        1 if result.get('confirmation_detected') else 0,
                        json.dumps(filled_fields),
                        result.get('error'),
                        job_id,
                        user_id
                    )
                )
                conn.commit()
            logger.info(f"[Worker] ✅ form_filling_jobs updated with status={status}")

            # Step 4.5: Update user_selected_jobs to mark as filled
            with get_db() as conn:
                conn.execute(
                    """UPDATE user_selected_jobs
                       SET is_filled = 1, filled_at = datetime('now')
                       WHERE job_id = ? AND user_id = ?""",
                    (job_id, user_id)
                )
                conn.commit()
            logger.info(f"[Worker] ✅ user_selected_jobs marked as filled")

            # Step 5: Mark as completed in Redis
            logger.info(f"[Worker] 📝 Marking job as completed in Redis...")
            await self.redis_queue.mark_completed(user_id, job_id, result)

            logger.info("=" * 60)
            logger.info(f"[Worker] ✅ JOB COMPLETED SUCCESSFULLY")
            logger.info(f"[Worker]    Job ID: {job_id}")
            logger.info(f"[Worker]    User ID: {user_id}")
            logger.info("=" * 60)
            
        except Exception as e:
            logger.error("=" * 60)
            logger.error(f"[Worker] ❌ JOB FAILED")
            logger.error(f"[Worker]    Job ID: {job_id}")
            logger.error(f"[Worker]    User ID: {user_id}")
            logger.error(f"[Worker]    Error: {e}")
            logger.error("=" * 60)
            logger.exception(e)

            # Update form_filling_jobs with failure
            try:
                from form_filler_poc.api import get_db
                with get_db() as conn:
                    conn.execute(
                        """UPDATE form_filling_jobs
                           SET status = 'failed',
                               completed_at = datetime('now'),
                               error_message = ?
                           WHERE job_id = ? AND user_id = ?""",
                        (str(e), job_id, user_id)
                    )
                    conn.commit()
                logger.info(f"[Worker] 📝 form_filling_jobs updated with failed status")
            except Exception as db_err:
                logger.error(f"[Worker] Failed to update form_filling_jobs: {db_err}")

            # Mark as failed in Redis (with retry)
            logger.info(f"[Worker] 🔄 Marking job as failed in Redis (will retry)...")
            await self.redis_queue.mark_failed(user_id, job_id, str(e), retry=True)

