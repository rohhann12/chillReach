"""
Email Reader Service - Reads emails from Gmail for OTP extraction.

This module provides functionality to:
1. Fetch recent emails from Gmail
2. Extract OTPs and verification links from emails
3. Parse email content for specific patterns

Usage:
    from form_filler_poc.services.email_reader import EmailReaderService

    reader = EmailReaderService()

    # Fetch recent emails
    emails = await reader.fetch_recent_emails(user_id="user123", max_results=10)

    # Extract OTP from emails
    otp = await reader.find_otp(user_id="user123", sender_contains="verify")

    # Find verification link
    link = await reader.find_verification_link(user_id="user123", sender_contains="verify")
"""

import re
import logging
import base64
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

import httpx

from .google_oauth import GoogleOAuthService

logger = logging.getLogger(__name__)

# Gmail API base URL
GMAIL_API_BASE = "https://gmail.googleapis.com/gmail/v1"


@dataclass
class Email:
    """Represents a parsed email message."""
    id: str
    thread_id: str
    subject: str
    sender: str
    recipient: str
    date: str
    snippet: str
    body_text: str
    body_html: str


class EmailReaderService:
    """
    Service for reading emails from Gmail.

    Uses Google OAuth to authenticate and fetch emails via the Gmail API.
    Provides utilities for extracting OTPs and verification links.
    """

    def __init__(self, oauth_service: Optional[GoogleOAuthService] = None):
        """
        Initialize the email reader service.

        Args:
            oauth_service: Optional GoogleOAuthService instance (creates one if not provided)
        """
        self.oauth = oauth_service or GoogleOAuthService()

    async def fetch_recent_emails(
        self,
        user_id: str,
        max_results: int = 10,
        query: Optional[str] = None,
        after_date: Optional[datetime] = None,
    ) -> List[Email]:
        """
        Fetch recent emails from the user's Gmail inbox.

        Args:
            user_id: The user ID to fetch emails for
            max_results: Maximum number of emails to fetch (default: 10)
            query: Optional Gmail search query (e.g., "from:verify@example.com")
            after_date: Only fetch emails after this date

        Returns:
            List of Email objects
        """
        access_token = await self.oauth.get_valid_access_token(user_id)

        # Build query
        search_query = query or ""
        if after_date:
            date_str = after_date.strftime("%Y/%m/%d")
            search_query = f"{search_query} after:{date_str}".strip()

        headers = {"Authorization": f"Bearer {access_token}"}

        async with httpx.AsyncClient() as client:
            # List messages
            params = {
                "maxResults": max_results,
                "labelIds": "INBOX",
            }
            if search_query:
                params["q"] = search_query

            response = await client.get(
                f"{GMAIL_API_BASE}/users/me/messages",
                headers=headers,
                params=params,
            )

            if response.status_code != 200:
                logger.error(f"Failed to list messages: {response.text}")
                raise Exception(f"Failed to list messages: {response.text}")

            messages_data = response.json()
            messages = messages_data.get("messages", [])

            # Fetch full message details
            emails = []
            for msg in messages:
                email = await self._fetch_message_details(client, headers, msg["id"])
                if email:
                    emails.append(email)

            logger.info(f"Fetched {len(emails)} emails for user {user_id}")
            return emails

    async def _fetch_message_details(
        self,
        client: httpx.AsyncClient,
        headers: Dict[str, str],
        message_id: str,
    ) -> Optional[Email]:
        """Fetch full details of a single message."""
        response = await client.get(
            f"{GMAIL_API_BASE}/users/me/messages/{message_id}",
            headers=headers,
            params={"format": "full"},
        )

        if response.status_code != 200:
            logger.warning(f"Failed to fetch message {message_id}: {response.text}")
            return None

        data = response.json()

        # Extract headers
        headers_list = data.get("payload", {}).get("headers", [])
        headers_dict = {h["name"].lower(): h["value"] for h in headers_list}

        # Extract body
        body_text, body_html = self._extract_body(data.get("payload", {}))

        return Email(
            id=data["id"],
            thread_id=data["threadId"],
            subject=headers_dict.get("subject", ""),
            sender=headers_dict.get("from", ""),
            recipient=headers_dict.get("to", ""),
            date=headers_dict.get("date", ""),
            snippet=data.get("snippet", ""),
            body_text=body_text,
            body_html=body_html,
        )

    def _extract_body(self, payload: Dict[str, Any]) -> tuple[str, str]:
        """Extract text and HTML body from email payload."""
        body_text = ""
        body_html = ""

        # Check direct body
        if "body" in payload and payload["body"].get("data"):
            mime_type = payload.get("mimeType", "")
            decoded = self._decode_base64(payload["body"]["data"])
            if "text/plain" in mime_type:
                body_text = decoded
            elif "text/html" in mime_type:
                body_html = decoded

        # Check parts
        for part in payload.get("parts", []):
            mime_type = part.get("mimeType", "")
            if part.get("body", {}).get("data"):
                decoded = self._decode_base64(part["body"]["data"])
                if "text/plain" in mime_type:
                    body_text = decoded
                elif "text/html" in mime_type:
                    body_html = decoded

            # Recursively check nested parts
            if part.get("parts"):
                nested_text, nested_html = self._extract_body(part)
                body_text = body_text or nested_text
                body_html = body_html or nested_html

        return body_text, body_html

    def _decode_base64(self, data: str) -> str:
        """Decode base64 URL-safe encoded data."""
        try:
            # Gmail uses URL-safe base64
            decoded = base64.urlsafe_b64decode(data + "==")
            return decoded.decode("utf-8", errors="replace")
        except Exception as e:
            logger.warning(f"Failed to decode base64: {e}")
            return ""

    async def find_otp(
        self,
        user_id: str,
        sender_contains: Optional[str] = None,
        subject_contains: Optional[str] = None,
        max_emails: int = 20,
        otp_length: int = 6,
    ) -> Optional[str]:
        """
        Find an OTP code in recent emails.

        Searches for common OTP patterns (4-8 digit codes).

        Args:
            user_id: The user ID to search emails for
            sender_contains: Filter by sender email containing this string
            subject_contains: Filter by subject containing this string
            max_emails: Maximum emails to search (default: 20)
            otp_length: Expected OTP length (default: 6)

        Returns:
            The OTP code if found, None otherwise
        """
        # Build query
        query_parts = []
        if sender_contains:
            query_parts.append(f"from:{sender_contains}")
        if subject_contains:
            query_parts.append(f"subject:{subject_contains}")

        query = " ".join(query_parts) if query_parts else None

        # Only look at recent emails (last 60 minutes)
        after_date = datetime.utcnow() - timedelta(minutes=60)

        emails = await self.fetch_recent_emails(
            user_id=user_id,
            max_results=max_emails,
            query=query,
            after_date=after_date,
        )

        # OTP patterns: standalone digits, codes after "code:", "OTP:", "verification code", etc.
        otp_patterns = [
            rf'\b(\d{{{otp_length}}})\b',  # Exact length digit sequence
            rf'(?:code|otp|pin|verification)[:\s]*(\d{{{otp_length}}})',  # After common keywords
            rf'(\d{{{otp_length}}})[:\s]*(?:is your|verification)',  # Before common phrases
        ]

        for email in emails:
            # Search in body text first, then snippet
            search_text = f"{email.body_text} {email.snippet} {email.subject}"

            for pattern in otp_patterns:
                match = re.search(pattern, search_text, re.IGNORECASE)
                if match:
                    otp = match.group(1)
                    logger.info(f"Found OTP '{otp}' in email from {email.sender}")
                    return otp

        logger.info(f"No OTP found in {len(emails)} emails for user {user_id}")
        return None

    async def find_otp_with_retry(
        self,
        user_id: str,
        sender_contains: Optional[str] = None,
        subject_contains: Optional[str] = None,
        max_emails: int = 20,
        otp_length: int = 6,
        max_attempts: int = 3,
    ) -> Optional[str]:
        """
        Find an OTP code in recent emails with retry logic and exponential backoff.

        Retries up to max_attempts times with increasing delays (10s, 20s, 30s).
        This handles cases where email delivery is slightly delayed.

        Args:
            user_id: The user ID to search emails for
            sender_contains: Filter by sender email containing this string
            subject_contains: Filter by subject containing this string
            max_emails: Maximum emails to search (default: 20)
            otp_length: Expected OTP length (default: 6)
            max_attempts: Maximum retry attempts (default: 3)

        Returns:
            The OTP code if found, None otherwise
        """
        import asyncio

        for attempt in range(max_attempts):
            logger.info(
                f"🔍 Searching for OTP (attempt {attempt + 1}/{max_attempts}) "
                f"for user {user_id}"
            )

            otp = await self.find_otp(
                user_id=user_id,
                sender_contains=sender_contains,
                subject_contains=subject_contains,
                max_emails=max_emails,
                otp_length=otp_length,
            )

            if otp:
                logger.info(f"✅ OTP found on attempt {attempt + 1}: {otp}")
                return otp

            # If not found and we have attempts remaining, wait with exponential backoff
            if attempt < max_attempts - 1:
                wait_time = (attempt + 1) * 10  # 10s, 20s, 30s
                logger.info(
                    f"⏳ OTP not found, waiting {wait_time}s before retry "
                    f"(attempt {attempt + 1}/{max_attempts})"
                )
                await asyncio.sleep(wait_time)

        logger.warning(
            f"❌ OTP not found after {max_attempts} attempts for user {user_id}"
        )
        return None

    async def find_verification_link(
        self,
        user_id: str,
        sender_contains: Optional[str] = None,
        subject_contains: Optional[str] = None,
        link_contains: Optional[str] = None,
        max_emails: int = 5,
    ) -> Optional[str]:
        """
        Find a verification link in recent emails.

        Args:
            user_id: The user ID to search emails for
            sender_contains: Filter by sender email containing this string
            subject_contains: Filter by subject containing this string
            link_contains: Filter links containing this string
            max_emails: Maximum emails to search

        Returns:
            The verification link if found, None otherwise
        """
        # Build query
        query_parts = []
        if sender_contains:
            query_parts.append(f"from:{sender_contains}")
        if subject_contains:
            query_parts.append(f"subject:{subject_contains}")

        query = " ".join(query_parts) if query_parts else None

        # Only look at recent emails (last 30 minutes)
        after_date = datetime.utcnow() - timedelta(minutes=30)

        emails = await self.fetch_recent_emails(
            user_id=user_id,
            max_results=max_emails,
            query=query,
            after_date=after_date,
        )

        # Link patterns: verification, confirm, activate, etc.
        link_keywords = ["verify", "confirm", "activate", "validate", "click", "complete"]
        url_pattern = r'https?://[^\s<>"\']+(?:verify|confirm|activate|validate|token|code)[^\s<>"\']*'

        for email in emails:
            # Search in HTML body first (for links), then text
            search_text = f"{email.body_html} {email.body_text}"

            # Find all URLs
            urls = re.findall(r'https?://[^\s<>"\']+', search_text)

            for url in urls:
                url_lower = url.lower()

                # Check if URL contains verification keywords
                if any(kw in url_lower for kw in link_keywords):
                    # Check link_contains filter
                    if link_contains and link_contains.lower() not in url_lower:
                        continue

                    logger.info(f"Found verification link in email from {email.sender}")
                    return url

            # Try specific verification URL pattern
            match = re.search(url_pattern, search_text, re.IGNORECASE)
            if match:
                url = match.group(0)
                if not link_contains or link_contains.lower() in url.lower():
                    logger.info(f"Found verification link in email from {email.sender}")
                    return url

        logger.info(f"No verification link found in {len(emails)} emails for user {user_id}")
        return None

    async def get_email_summary(
        self,
        user_id: str,
        max_results: int = 10,
    ) -> List[Dict[str, str]]:
        """
        Get a summary of recent emails (useful for debugging).

        Args:
            user_id: The user ID to get emails for
            max_results: Maximum number of emails

        Returns:
            List of email summaries with sender, subject, date, and snippet
        """
        emails = await self.fetch_recent_emails(user_id=user_id, max_results=max_results)

        return [
            {
                "id": email.id,
                "sender": email.sender,
                "subject": email.subject,
                "date": email.date,
                "snippet": email.snippet[:100] + "..." if len(email.snippet) > 100 else email.snippet,
            }
            for email in emails
        ]
