"""
Resume Storage Service - Local folder and S3 integration for resume management.

This module provides functionality to:
1. Fetch resumes from local 'resumes' folder (primary source)
2. Store resumes in S3 (organized by user_id) as backup
3. Fetch resumes from S3 to local temp files
4. Provide file paths for browser-use agent to upload

Local Resume Folder Structure:
    resumes/
        {user_id}_resume.pdf      # e.g., user123_resume.pdf
        {any_name}.pdf            # Falls back to first PDF if no user match

Usage:
    from form_filler_poc.services.resume_storage import ResumeStorageService

    storage = ResumeStorageService()

    # Upload a resume
    s3_key = await storage.upload_resume(user_id, local_file_path)

    # Fetch resume for form filling (checks local folder first, then S3)
    local_path = await storage.fetch_resume(user_id)
"""

import asyncio
import logging
import os
import tempfile
import shutil
from pathlib import Path
from typing import Optional, List

try:
    import boto3
    from botocore.exceptions import ClientError, NoCredentialsError
    HAS_BOTO3 = True
except ImportError:
    HAS_BOTO3 = False
    logger = logging.getLogger(__name__)
    logger.warning("boto3 not installed - S3 storage disabled")

logger = logging.getLogger(__name__)

# Local resumes folder path
LOCAL_RESUMES_FOLDER = Path(__file__).parent.parent / "resumes"


class ResumeStorageService:
    """
    Resume storage service with local folder and S3 support.

    Priority order for fetching resumes:
    1. Local 'resumes' folder (fastest, no network required)
    2. S3 bucket (if configured)

    Local folder naming conventions:
    - {user_id}_resume.pdf (exact user match)
    - {user_id}.pdf (user ID as filename)
    - Any .pdf file (fallback if no user match)
    """

    def __init__(
        self,
        bucket_name: Optional[str] = None,
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None,
        aws_region: Optional[str] = None,
        local_folder: Optional[Path] = None,
    ):
        """
        Initialize resume storage.

        Args:
            bucket_name: S3 bucket name (or RESUME_S3_BUCKET env var)
            aws_access_key_id: AWS access key (or AWS_ACCESS_KEY_ID env var)
            aws_secret_access_key: AWS secret key (or AWS_SECRET_ACCESS_KEY env var)
            aws_region: AWS region (or AWS_REGION env var, default: us-east-1)
            local_folder: Local folder to look for resumes (default: ./resumes)
        """
        self.local_folder = local_folder or LOCAL_RESUMES_FOLDER
        self.bucket_name = bucket_name or os.getenv("RESUME_S3_BUCKET")
        self.aws_region = aws_region or os.getenv("AWS_REGION", "us-east-1")

        # Initialize S3 client only if boto3 is available and bucket is configured
        self.s3_client = None
        if HAS_BOTO3 and self.bucket_name:
            try:
                self.s3_client = boto3.client(
                    "s3",
                    aws_access_key_id=aws_access_key_id or os.getenv("AWS_ACCESS_KEY_ID"),
                    aws_secret_access_key=aws_secret_access_key or os.getenv("AWS_SECRET_ACCESS_KEY"),
                    region_name=self.aws_region,
                )
                logger.info(f"S3 storage initialized with bucket: {self.bucket_name}")
            except Exception as e:
                logger.warning(f"Failed to initialize S3 client: {e}")

        # Cache for downloaded resumes (user_id -> local_path)
        self._local_cache: dict[str, str] = {}

        # Ensure local folder exists
        self.local_folder.mkdir(parents=True, exist_ok=True)
        logger.info(f"ResumeStorageService initialized. Local folder: {self.local_folder}")

    def _find_local_resume(self, user_id: str) -> Optional[Path]:
        """
        Find a resume in the local folder for the given user.

        Searches in order:
        1. {user_id}_resume.pdf
        2. {user_id}.pdf
        3. Files containing user_id in the name
        4. Any single PDF file (if only one exists)

        Returns:
            Path to the resume file, or None if not found
        """
        if not self.local_folder.exists():
            return None

        # Get all PDF files in the folder
        pdf_files = list(self.local_folder.glob("*.pdf"))
        if not pdf_files:
            return None

        # Try exact matches first
        user_id_lower = user_id.lower()
        for pattern in [f"{user_id}_resume.pdf", f"{user_id}.pdf", f"{user_id}_*.pdf"]:
            matches = list(self.local_folder.glob(pattern))
            if matches:
                logger.info(f"Found local resume for user {user_id}: {matches[0]}")
                return matches[0]

        # Try case-insensitive partial match
        for pdf in pdf_files:
            if user_id_lower in pdf.name.lower():
                logger.info(f"Found local resume (partial match) for user {user_id}: {pdf}")
                return pdf

        # Fallback: if there's only one PDF, use it
        if len(pdf_files) == 1:
            logger.info(f"Using only available resume for user {user_id}: {pdf_files[0]}")
            return pdf_files[0]

        # Fallback: use the first PDF (sorted by name)
        logger.info(f"No user-specific resume found, using first available: {pdf_files[0]}")
        return sorted(pdf_files)[0]
    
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
        Upload a resume. Saves to local folder and optionally to S3.

        Args:
            user_id: User identifier
            local_file_path: Path to local resume file
            filename: Optional custom filename (default: resume.pdf)

        Returns:
            Path or S3 key where the file was saved
        """
        local_path = Path(local_file_path)
        if not local_path.exists():
            raise FileNotFoundError(f"Resume file not found: {local_file_path}")

        # Always save to local folder
        fname = filename or f"{user_id}_resume{local_path.suffix}"
        dest_path = self.local_folder / fname
        shutil.copy2(str(local_path), str(dest_path))
        logger.info(f"Saved resume for user {user_id} to local folder: {dest_path}")

        # Optionally upload to S3
        if not self.s3_client or not self.bucket_name:
            return str(dest_path)

        # Also upload to S3 for backup
        s3_key = self._get_s3_key(user_id, fname)

        try:
            # Run upload in executor to not block
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: self.s3_client.upload_file(
                    str(dest_path),
                    self.bucket_name,
                    s3_key,
                    ExtraArgs={"ContentType": "application/pdf"}
                )
            )
            logger.info(f"Also uploaded resume for user {user_id} to s3://{self.bucket_name}/{s3_key}")
            return s3_key
        except Exception as e:
            logger.warning(f"Failed to upload resume to S3 (local copy saved): {e}")
            return str(dest_path)
    
    async def fetch_resume(
        self,
        user_id: str,
        filename: str = "resume.pdf",
        force_download: bool = False,
    ) -> Optional[str]:
        """
        Fetch a user's resume. Checks local folder first, then S3.

        Args:
            user_id: User identifier
            filename: Resume filename in S3 (only used for S3 fallback)
            force_download: Force re-download from S3 even if cached

        Returns:
            Local file path to the resume, or None if not found
        """
        # Check cache first
        cache_key = f"{user_id}/{filename}"
        if not force_download and cache_key in self._local_cache:
            cached_path = self._local_cache[cache_key]
            if Path(cached_path).exists():
                logger.info(f"Using cached resume for user {user_id}: {cached_path}")
                return cached_path

        # Priority 1: Check local folder
        local_resume = self._find_local_resume(user_id)
        if local_resume and local_resume.exists():
            # Return the absolute path directly (no need to copy)
            local_path = str(local_resume.absolute())
            self._local_cache[cache_key] = local_path
            logger.info(f"Using local resume for user {user_id}: {local_path}")
            return local_path

        # Priority 2: Fetch from S3 (if configured)
        if not self.s3_client or not self.bucket_name:
            logger.warning("No local resume found and S3 not configured.")
            return None

        # Legacy cache check for S3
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

