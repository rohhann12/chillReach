"""
Redis-based job application queue manager.

Handles job queuing, dequeuing, and status tracking using Redis.
"""

import os
import redis.asyncio as redis
import json
import logging
from datetime import datetime
from typing import List, Dict, Optional, Any

logger = logging.getLogger(__name__)


class RedisJobQueue:
    """
    Redis-based job application queue.
    
    Redis key structure:
    - queue:{user_id} -> List (FIFO queue of job_ids)
    - job:{user_id}:{job_id} -> Hash (job metadata)
    - stats:{user_id} -> Hash (user statistics)
    """
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        """
        Initialize Redis connection.
        
        Args:
            redis_url: Redis connection URL
        """
        self.redis_url = redis_url
        self.redis_client = None
        logger.info(f"[RedisQueue] Initialized with URL: {redis_url}")
    
    
    async def connect(self):
        """Establish Redis connection"""
        if self.redis_client is None:
            self.redis_client = await redis.from_url(
                self.redis_url,
                decode_responses=True,
                encoding="utf-8"
            )
            logger.info("[RedisQueue] Connected to Redis")
    
    
    async def disconnect(self):
        """Close Redis connection"""
        if self.redis_client:
            await self.redis_client.close()
            logger.info("[RedisQueue] Disconnected from Redis")
    
    
    async def add_jobs(self, user_id: str, job_ids: List[str]) -> Dict[str, Any]:
        """
        Add jobs to user's queue.
        
        Args:
            user_id: User ID
            job_ids: List of job IDs to add
            
        Returns:
            Dict with queued count and queue size
        """
        await self.connect()
        
        queue_key = f"queue:{user_id}"
        added_count = 0
        skipped_count = 0
        
        logger.info(f"[RedisQueue] Adding {len(job_ids)} jobs for user {user_id}")
        
        for job_id in job_ids:
            job_key = f"job:{user_id}:{job_id}"
            
            # Check if job already exists
            exists = await self.redis_client.exists(job_key)
            
            if exists:
                logger.info(f"[RedisQueue] Job {job_id} already queued for user {user_id}, skipping")
                skipped_count += 1
                continue
            
            # Add to queue (RPUSH adds to end of list)
            await self.redis_client.rpush(queue_key, job_id)
            
            # Store job metadata
            job_metadata = {
                "job_id": job_id,
                "user_id": user_id,
                "status": "pending",
                "added_at": datetime.utcnow().isoformat(),
                "retry_count": "0"
            }
            await self.redis_client.hset(job_key, mapping=job_metadata)
            
            # Set expiry (7 days)
            await self.redis_client.expire(job_key, 7 * 24 * 60 * 60)
            
            added_count += 1
            logger.info(f"[RedisQueue] Added job {job_id} to queue for user {user_id}")
        
        # Update user stats
        if added_count > 0:
            await self._update_stats(user_id, "total_queued", added_count)
        
        # Get current queue size
        queue_size = await self.redis_client.llen(queue_key)
        
        logger.info(f"[RedisQueue] User {user_id}: added={added_count}, skipped={skipped_count}, queue_size={queue_size}")
        
        return {
            "queued": added_count,
            "skipped": skipped_count,
            "queue_size": queue_size
        }
    
    
    async def get_next_job(self) -> Optional[Dict[str, Any]]:
        """
        Get next job from any user's queue (round-robin).
        
        Returns:
            Job dict or None if no jobs available
        """
        await self.connect()
        
        # Find all user queues using SCAN
        cursor = 0
        pattern = "queue:*"
        
        while True:
            cursor, keys = await self.redis_client.scan(cursor, match=pattern, count=10)
            
            for queue_key in keys:
                # Try to pop from front of queue (LPOP)
                job_id = await self.redis_client.lpop(queue_key)
                
                if job_id:
                    # Extract user_id from key (queue:{user_id})
                    user_id = queue_key.split(":", 1)[1]

                    # Get job metadata
                    job_key = f"job:{user_id}:{job_id}"
                    job_data = await self.redis_client.hgetall(job_key)

                    if not job_data:
                        logger.warning(f"[RedisQueue] Job metadata not found for {job_key}")
                        continue

                    # Update status to processing
                    await self.redis_client.hset(job_key, "status", "processing")
                    await self.redis_client.hset(job_key, "started_at", datetime.utcnow().isoformat())

                    # Enhanced logging for job pop
                    logger.info("=" * 50)
                    logger.info(f"[RedisQueue] 📤 JOB POPPED FROM QUEUE")
                    logger.info(f"[RedisQueue]    Queue: {queue_key}")
                    logger.info(f"[RedisQueue]    Job ID: {job_id}")
                    logger.info(f"[RedisQueue]    User ID: {user_id}")
                    logger.info(f"[RedisQueue]    Added At: {job_data.get('added_at', 'unknown')}")
                    logger.info(f"[RedisQueue]    Retry Count: {job_data.get('retry_count', '0')}")
                    logger.info(f"[RedisQueue]    Status changed: pending -> processing")
                    logger.info("=" * 50)

                    return {
                        "job_id": job_id,
                        "user_id": user_id,
                        **job_data
                    }

            if cursor == 0:
                break

        # No jobs in any queue
        return None


    async def mark_completed(self, user_id: str, job_id: str, result: Optional[Dict] = None):
        """
        Mark job as completed.

        Args:
            user_id: User ID
            job_id: Job ID
            result: Optional result data
        """
        await self.connect()

        job_key = f"job:{user_id}:{job_id}"

        await self.redis_client.hset(job_key, "status", "completed")
        await self.redis_client.hset(job_key, "completed_at", datetime.utcnow().isoformat())

        if result:
            await self.redis_client.hset(job_key, "result", json.dumps(result))

        # Update stats
        await self._update_stats(user_id, "total_completed", 1)

        logger.info(f"[RedisQueue] Marked job {job_id} as completed for user {user_id}")


    async def mark_failed(self, user_id: str, job_id: str, error: str, retry: bool = True):
        """
        Mark job as failed or retry.

        Args:
            user_id: User ID
            job_id: Job ID
            error: Error message
            retry: Whether to retry the job
        """
        await self.connect()

        job_key = f"job:{user_id}:{job_id}"

        # Increment retry count
        retry_count = await self.redis_client.hincrby(job_key, "retry_count", 1)

        max_retries = 3

        if retry and retry_count < max_retries:
            # Put back in queue for retry
            queue_key = f"queue:{user_id}"
            await self.redis_client.rpush(queue_key, job_id)
            await self.redis_client.hset(job_key, "status", "pending")
            await self.redis_client.hset(job_key, "last_error", error[:500])
            logger.info(f"[RedisQueue] Retrying job {job_id} for user {user_id} (attempt {retry_count}/{max_retries})")
        else:
            # Mark as failed permanently
            await self.redis_client.hset(job_key, "status", "failed")
            await self.redis_client.hset(job_key, "failed_at", datetime.utcnow().isoformat())
            await self.redis_client.hset(job_key, "error", error[:500])
            await self._update_stats(user_id, "total_failed", 1)
            logger.error(f"[RedisQueue] Marked job {job_id} as failed for user {user_id}: {error}")


    async def get_queue_status(self, user_id: str) -> Dict[str, Any]:
        """
        Get user's queue status.

        Args:
            user_id: User ID

        Returns:
            Dict with queue statistics
        """
        await self.connect()

        queue_key = f"queue:{user_id}"
        stats_key = f"stats:{user_id}"

        # Get queue size (pending jobs)
        pending = await self.redis_client.llen(queue_key)

        # Get stats
        stats = await self.redis_client.hgetall(stats_key)

        return {
            "pending": pending,
            "total_queued": int(stats.get("total_queued", 0)),
            "total_completed": int(stats.get("total_completed", 0)),
            "total_failed": int(stats.get("total_failed", 0))
        }


    async def _update_stats(self, user_id: str, field: str, increment: int):
        """
        Update user statistics.

        Args:
            user_id: User ID
            field: Stat field name
            increment: Amount to increment
        """
        stats_key = f"stats:{user_id}"
        await self.redis_client.hincrby(stats_key, field, increment)


    async def take_snapshot(self):
        """
        Trigger Redis snapshot (BGSAVE).

        Saves current state to disk asynchronously.
        """
        await self.connect()

        try:
            await self.redis_client.bgsave()
            logger.info("[RedisQueue] Snapshot triggered (BGSAVE)")
        except Exception as e:
            logger.error(f"[RedisQueue] Snapshot failed: {e}")


# Global instance
_redis_queue = None


def get_redis_queue() -> RedisJobQueue:
    """Get or create global RedisJobQueue instance"""
    global _redis_queue
    if _redis_queue is None:
        # Get Redis URL from environment, default to localhost for development
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
        _redis_queue = RedisJobQueue(redis_url=redis_url)
    return _redis_queue

