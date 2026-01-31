"""
Google OAuth Service - OAuth2 authentication for Gmail access.

This module provides functionality to:
1. Generate OAuth authorization URLs
2. Handle OAuth callbacks and exchange codes for tokens
3. Store and refresh OAuth tokens
4. Provide access to Gmail API for reading emails

Required Environment Variables:
- GOOGLE_CLIENT_ID: Google OAuth client ID
- GOOGLE_CLIENT_SECRET: Google OAuth client secret
- GOOGLE_REDIRECT_URI: OAuth redirect URI (e.g., http://localhost:3000/api/auth/google/callback)

Usage:
    from form_filler_poc.services.google_oauth import GoogleOAuthService

    oauth = GoogleOAuthService()

    # Get authorization URL for user to login
    auth_url = oauth.get_authorization_url(user_id="user123")

    # After user authorizes, exchange code for tokens
    tokens = await oauth.exchange_code(code="...", user_id="user123")

    # Read emails
    emails = await oauth.fetch_recent_emails(user_id="user123", max_results=10)
"""

import os
import json
import logging
import sqlite3
import base64
import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any, List
from contextlib import contextmanager

import httpx

logger = logging.getLogger(__name__)

# Database path - same as main api.py
DB_PATH = Path(__file__).parent.parent / "data" / "app.db"

# Google OAuth endpoints
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"
GMAIL_API_BASE = "https://gmail.googleapis.com/gmail/v1"

# Required Gmail scopes
GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",  # Read emails
    "openid",
    "email",
    "profile",
]


@contextmanager
def get_db():
    """Get database connection."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


class GoogleOAuthService:
    """
    Google OAuth2 service for Gmail API access.

    Handles the full OAuth flow including:
    - Generating authorization URLs
    - Exchanging authorization codes for tokens
    - Storing and refreshing tokens
    - Making authenticated Gmail API requests
    """

    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        redirect_uri: Optional[str] = None,
    ):
        """
        Initialize Google OAuth service.

        Args:
            client_id: Google OAuth client ID (or GOOGLE_CLIENT_ID env var)
            client_secret: Google OAuth client secret (or GOOGLE_CLIENT_SECRET env var)
            redirect_uri: OAuth redirect URI (or GOOGLE_REDIRECT_URI env var)
        """
        self.client_id = client_id or os.getenv("GOOGLE_CLIENT_ID")
        self.client_secret = client_secret or os.getenv("GOOGLE_CLIENT_SECRET")
        self.redirect_uri = redirect_uri or os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:3000/api/auth/google/callback")

        # Per-user locks to prevent concurrent token refresh race conditions
        self._token_refresh_locks: Dict[str, asyncio.Lock] = {}

        if not self.client_id or not self.client_secret:
            logger.warning("=" * 80)
            logger.warning("⚠️  GOOGLE OAUTH NOT CONFIGURED")
            logger.warning("=" * 80)
            logger.warning("Email reading features (OTP extraction) will not work without Google OAuth.")
            logger.warning("")
            logger.warning("To set up Google OAuth:")
            logger.warning("1. Go to: https://console.cloud.google.com/apis/credentials")
            logger.warning("2. Create OAuth 2.0 Client ID credentials")
            logger.warning("3. Add these to your .env file:")
            logger.warning("   GOOGLE_CLIENT_ID=your_client_id.apps.googleusercontent.com")
            logger.warning("   GOOGLE_CLIENT_SECRET=your_client_secret")
            logger.warning("   GOOGLE_REDIRECT_URI=http://localhost:3000/api/auth/google/callback")
            logger.warning("")
            logger.warning("See GOOGLE_OAUTH_SETUP.md for detailed instructions.")
            logger.warning("=" * 80)

    def get_authorization_url(self, user_id: str, state: Optional[str] = None) -> str:
        """
        Generate the Google OAuth authorization URL.

        Args:
            user_id: User ID to associate with the OAuth flow
            state: Optional state parameter for CSRF protection

        Returns:
            The authorization URL to redirect the user to
        """
        if not self.client_id:
            raise ValueError("Google OAuth client ID not configured")

        # Include user_id in state for callback identification
        state_data = json.dumps({"user_id": user_id, "custom_state": state or ""})
        encoded_state = base64.urlsafe_b64encode(state_data.encode()).decode()

        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": " ".join(GMAIL_SCOPES),
            "access_type": "offline",  # Get refresh token
            "prompt": "consent",  # Always show consent screen for refresh token
            "state": encoded_state,
        }

        query_string = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{GOOGLE_AUTH_URL}?{query_string}"

    async def exchange_code(self, code: str, user_id: str) -> Dict[str, Any]:
        """
        Exchange an authorization code for access and refresh tokens.

        Args:
            code: The authorization code from the OAuth callback
            user_id: The user ID to store the tokens for

        Returns:
            Dict with access_token, refresh_token, expires_at, and user info
        """
        if not self.client_id or not self.client_secret:
            raise ValueError("Google OAuth credentials not configured")

        async with httpx.AsyncClient() as client:
            # Exchange code for tokens
            response = await client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": self.redirect_uri,
                },
            )

            if response.status_code != 200:
                error_detail = response.json() if response.content else response.text
                logger.error(f"Token exchange failed: {error_detail}")
                raise Exception(f"Token exchange failed: {error_detail}")

            token_data = response.json()

            # Calculate expiry time
            expires_in = token_data.get("expires_in", 3600)
            expires_at = datetime.utcnow() + timedelta(seconds=expires_in)

            # Store tokens in database
            self._store_tokens(
                user_id=user_id,
                access_token=token_data["access_token"],
                refresh_token=token_data.get("refresh_token"),
                token_type=token_data.get("token_type", "Bearer"),
                expires_at=expires_at,
                scopes=" ".join(GMAIL_SCOPES),
            )

            logger.info(f"Stored Google OAuth tokens for user {user_id}")

            return {
                "access_token": token_data["access_token"],
                "refresh_token": token_data.get("refresh_token"),
                "expires_at": expires_at.isoformat(),
                "scopes": GMAIL_SCOPES,
            }

    async def refresh_access_token(self, user_id: str) -> str:
        """
        Refresh the access token using the stored refresh token.

        Args:
            user_id: The user ID to refresh tokens for

        Returns:
            The new access token
        """
        # Get stored refresh token
        with get_db() as conn:
            row = conn.execute(
                "SELECT refresh_token FROM google_oauth_tokens WHERE user_id = ?",
                (user_id,)
            ).fetchone()

            if not row or not row["refresh_token"]:
                raise ValueError(f"No refresh token found for user {user_id}")

            refresh_token = row["refresh_token"]

        async with httpx.AsyncClient() as client:
            response = await client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                },
            )

            if response.status_code != 200:
                error_detail = response.json() if response.content else response.text
                logger.error(f"Token refresh failed: {error_detail}")
                raise Exception(f"Token refresh failed: {error_detail}")

            token_data = response.json()

            # Calculate expiry time
            expires_in = token_data.get("expires_in", 3600)
            expires_at = datetime.utcnow() + timedelta(seconds=expires_in)

            # Update tokens in database
            with get_db() as conn:
                conn.execute(
                    """UPDATE google_oauth_tokens
                       SET access_token = ?, expires_at = ?, updated_at = ?
                       WHERE user_id = ?""",
                    (token_data["access_token"], expires_at.isoformat(), datetime.utcnow().isoformat(), user_id)
                )
                conn.commit()

            logger.info(f"Refreshed Google OAuth token for user {user_id}")
            return token_data["access_token"]

    async def get_valid_access_token(self, user_id: str) -> str:
        """
        Get a valid access token, refreshing if necessary.

        Uses per-user locks to prevent race conditions when multiple concurrent
        requests trigger token refresh simultaneously.

        Args:
            user_id: The user ID to get the token for

        Returns:
            A valid access token
        """
        # Get or create lock for this user
        if user_id not in self._token_refresh_locks:
            self._token_refresh_locks[user_id] = asyncio.Lock()

        # Acquire lock to prevent concurrent refresh for same user
        async with self._token_refresh_locks[user_id]:
            with get_db() as conn:
                row = conn.execute(
                    "SELECT access_token, expires_at FROM google_oauth_tokens WHERE user_id = ?",
                    (user_id,)
                ).fetchone()

                if not row:
                    raise ValueError(f"No Google OAuth tokens found for user {user_id}")

                access_token = row["access_token"]
                expires_at_str = row["expires_at"]

                # Check if token is expired or about to expire (5 min buffer)
                try:
                    expires_at = datetime.fromisoformat(expires_at_str)
                    if datetime.utcnow() >= expires_at - timedelta(minutes=5):
                        logger.info(f"🔒 Acquired lock for token refresh (user {user_id})")
                        logger.info(f"Access token expired for user {user_id}, refreshing...")
                        new_token = await self.refresh_access_token(user_id)
                        logger.info(f"🔓 Released lock after token refresh (user {user_id})")
                        return new_token
                except Exception as e:
                    logger.warning(f"Could not parse expiry time, refreshing token: {e}")
                    logger.info(f"🔒 Acquired lock for token refresh (user {user_id})")
                    new_token = await self.refresh_access_token(user_id)
                    logger.info(f"🔓 Released lock after token refresh (user {user_id})")
                    return new_token

                return access_token

    def _store_tokens(
        self,
        user_id: str,
        access_token: str,
        refresh_token: Optional[str],
        token_type: str,
        expires_at: datetime,
        scopes: str,
    ):
        """Store OAuth tokens in the database."""
        with get_db() as conn:
            # Use INSERT OR REPLACE to update existing tokens
            conn.execute(
                """INSERT OR REPLACE INTO google_oauth_tokens
                   (user_id, access_token, refresh_token, token_type, expires_at, scopes, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id,
                    access_token,
                    refresh_token,
                    token_type,
                    expires_at.isoformat(),
                    scopes,
                    datetime.utcnow().isoformat(),
                    datetime.utcnow().isoformat(),
                )
            )
            conn.commit()

    def has_valid_tokens(self, user_id: str) -> bool:
        """Check if a user has valid Google OAuth tokens."""
        with get_db() as conn:
            row = conn.execute(
                "SELECT id FROM google_oauth_tokens WHERE user_id = ?",
                (user_id,)
            ).fetchone()
            return row is not None

    async def revoke_tokens(self, user_id: str):
        """Revoke and delete stored tokens for a user."""
        with get_db() as conn:
            row = conn.execute(
                "SELECT access_token FROM google_oauth_tokens WHERE user_id = ?",
                (user_id,)
            ).fetchone()

            if row:
                # Try to revoke the token with Google
                try:
                    async with httpx.AsyncClient() as client:
                        await client.post(
                            "https://oauth2.googleapis.com/revoke",
                            params={"token": row["access_token"]},
                        )
                except Exception as e:
                    logger.warning(f"Failed to revoke token with Google: {e}")

                # Delete from database
                conn.execute("DELETE FROM google_oauth_tokens WHERE user_id = ?", (user_id,))
                conn.commit()
                logger.info(f"Revoked Google OAuth tokens for user {user_id}")
