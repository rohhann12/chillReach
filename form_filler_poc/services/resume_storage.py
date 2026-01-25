"""
Resume Storage Service - S3 integration for resume management.

This module provides functionality to:
1. Store resumes in S3 (organized by user_id)
2. Fetch resumes from S3 to local temp files
3. Provide file paths for browser-use agent to upload

Usage:
	from form_filler_poc.services.resume_storage import ResumeStorageService
    
    storage = ResumeStorageService()
    
    # Upload a resume
    s3_key = await storage.upload_resume(user_id, local_file_path)
    
    # Fetch resume for form filling
    local_path = await storage.fetch_resume(user_id)
"""

import asyncio
import logging
import os
import tempfile
from pathlib import Path
from typing import Optional

import boto3
from botocore.exceptions import ClientError, NoCredentialsError

logger = logging.getLogger(__name__)


class ResumeStorageService:
    """
    S3-based resume storage service.
    
    Stores resumes in S3 with the structure:
        s3://{bucket}/resumes/{user_id}/resume.pdf
    """
    
    def __init__(
        self,
        bucket_name: Optional[str] = None,
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None,
        aws_region: Optional[str] = None,
    ):
        """
        Initialize S3 resume storage.
        
        Args:
            bucket_name: S3 bucket name (or RESUME_S3_BUCKET env var)
            aws_access_key_id: AWS access key (or AWS_ACCESS_KEY_ID env var)
            aws_secret_access_key: AWS secret key (or AWS_SECRET_ACCESS_KEY env var)
            aws_region: AWS region (or AWS_REGION env var, default: us-east-1)
        """
        self.bucket_name = bucket_name or os.getenv("RESUME_S3_BUCKET")
        self.aws_region = aws_region or os.getenv("AWS_REGION", "us-east-1")
        
        # Initialize S3 client
        self.s3_client = boto3.client(
            "s3",
            aws_access_key_id=aws_access_key_id or os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=aws_secret_access_key or os.getenv("AWS_SECRET_ACCESS_KEY"),
            region_name=self.aws_region,
        )
        
        # Cache for downloaded resumes (user_id -> local_path)
        self._local_cache: dict[str, str] = {}
        
        logger.info(f"ResumeStorageService initialized with bucket: {self.bucket_name}")
    
    def _get_s3_key(self, user_id: str, filename: str = "resume.pdf") -> str:
        """Get the S3 key for a user's resume."""
        return f"resumes/{user_id}/{filename}"
    
    async def upload_resume(
        self,
        user_id: str,
        local_file_path: str,
        filename: Optional[str] = None,
    ) -> str:
        """
        Upload a resume to S3.
        
        Args:
            user_id: User identifier
            local_file_path: Path to local resume file
            filename: Optional custom filename (default: resume.pdf)
        
        Returns:
            S3 key where the file was uploaded
        """
        if not self.bucket_name:
            raise ValueError("S3 bucket not configured. Set RESUME_S3_BUCKET env var.")
        
        local_path = Path(local_file_path)
        if not local_path.exists():
            raise FileNotFoundError(f"Resume file not found: {local_file_path}")
        
        # Use original filename or default
        fname = filename or local_path.name
        s3_key = self._get_s3_key(user_id, fname)
        
        try:
            # Run upload in executor to not block
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: self.s3_client.upload_file(
                    str(local_path),
                    self.bucket_name,
                    s3_key,
                    ExtraArgs={"ContentType": "application/pdf"}
                )
            )
            logger.info(f"Uploaded resume for user {user_id} to s3://{self.bucket_name}/{s3_key}")
            return s3_key
        except (ClientError, NoCredentialsError) as e:
            logger.error(f"Failed to upload resume: {e}")
            raise
    
    async def fetch_resume(
        self,
        user_id: str,
        filename: str = "resume.pdf",
        force_download: bool = False,
    ) -> Optional[str]:
        """
        Fetch a user's resume from S3 to a local temp file.
        
        Args:
            user_id: User identifier
            filename: Resume filename in S3
            force_download: Force re-download even if cached
        
        Returns:
            Local file path to the downloaded resume, or None if not found
        """
        if not self.bucket_name:
            logger.warning("S3 bucket not configured. Cannot fetch resume.")
            return None
        
        # Check cache first
        cache_key = f"{user_id}/{filename}"
        if not force_download and cache_key in self._local_cache:
            cached_path = self._local_cache[cache_key]
            if Path(cached_path).exists():
                logger.info(f"Using cached resume for user {user_id}: {cached_path}")
                return cached_path
        
        s3_key = self._get_s3_key(user_id, filename)
        
        # Create temp file with proper extension
        suffix = Path(filename).suffix or ".pdf"
        temp_file = tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix,
            prefix=f"resume_{user_id}_"
        )
        local_path = temp_file.name
        temp_file.close()
        
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: self.s3_client.download_file(
                    self.bucket_name,
                    s3_key,
                    local_path
                )
            )
            
            # Cache the path
            self._local_cache[cache_key] = local_path
            logger.info(f"Downloaded resume for user {user_id} to {local_path}")
            return local_path
            
        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            if error_code == "404" or error_code == "NoSuchKey":
                logger.warning(f"No resume found for user {user_id} in S3")
            else:
                logger.error(f"Failed to download resume: {e}")
            # Clean up temp file
            Path(local_path).unlink(missing_ok=True)
            return None
        except NoCredentialsError as e:
            logger.error(f"AWS credentials not configured: {e}")
            Path(local_path).unlink(missing_ok=True)
            return None

