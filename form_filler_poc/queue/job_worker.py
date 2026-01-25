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
                    logger.debug("[Worker] All slots busy, waiting...")
                    await asyncio.sleep(self.poll_interval)
                    continue
                
                # Get next job from Redis
                job_item = await self.redis_queue.get_next_job()
                
                if not job_item:
                    logger.debug("[Worker] No pending jobs, waiting...")
                    await asyncio.sleep(self.poll_interval)
                    continue
                
                # Start processing job
                task = asyncio.create_task(self._process_job(job_item))
                self.active_tasks.add(task)
                
                logger.info(f"[Worker] Started processing job {job_item['job_id']} for user {job_item['user_id']} (active: {len(self.active_tasks)}/{self.max_concurrent})")
                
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
        
        logger.info(f"[Worker] Processing job {job_id} for user {user_id}")
        
        try:
            # Import here to avoid circular imports
            from form_filler_poc.auto_apply import run_auto_apply_tool
            from form_filler_poc.api import get_memory_store, get_db
            
            # Step 1: Get user profile from ChromaDB
            logger.info(f"[Worker] Fetching user profile from ChromaDB for user {user_id}")
            memory = get_memory_store()
            user_profile = memory.get_all_user_data(user_id)
            
            if not user_profile or all(not v for v in user_profile.values()):
                raise Exception("User profile not found in ChromaDB")
            
            logger.info(f"[Worker] User profile loaded: {list(user_profile.keys())} sections")
            
            # Step 2: Get job details from database
            logger.info(f"[Worker] Fetching job details for job {job_id}")
            with get_db() as conn:
                job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            
            if not job:
                raise Exception(f"Job {job_id} not found in database")
            
            job_dict = dict(job)
            apply_url = job_dict.get('applyUrl')
            company_name = job_dict.get('companyName', 'Unknown')
            
            if not apply_url:
                raise Exception("Job has no application URL")
            
            logger.info(f"[Worker] Job details: {company_name} - {apply_url}")
            
            # Step 3: Call auto-apply tool
            logger.info(f"[Worker] Starting auto-apply tool for job {job_id}")
            
            result = await run_auto_apply_tool(
                user_id=user_id,
                job_id=job_id,
                apply_url=apply_url,
                user_profile=user_profile,
                job_details=job_dict
            )
            
            logger.info(f"[Worker] Auto-apply completed: {result}")
            
            # Step 4: Mark as completed in Redis
            await self.redis_queue.mark_completed(user_id, job_id, result)
            
            logger.info(f"[Worker] ✓ Successfully completed job {job_id} for user {user_id}")
            
        except Exception as e:
            logger.error(f"[Worker] ✗ Failed to process job {job_id} for user {user_id}: {e}")
            logger.exception(e)
            
            # Mark as failed (with retry)
            await self.redis_queue.mark_failed(user_id, job_id, str(e), retry=True)

