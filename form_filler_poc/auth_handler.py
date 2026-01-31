"""
Authentication Handler for Form Filler.

Provides tools for handling sign-in flows including:
- Email/password login
- OAuth redirects
"""

import asyncio
import logging
from typing import Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class AuthState(Enum):
    """Authentication flow states."""
    NOT_STARTED = "not_started"
    EMAIL_ENTERED = "email_entered"
    PASSWORD_ENTERED = "password_entered"
    AWAITING_OTP = "awaiting_otp"
    OTP_ENTERED = "otp_entered"
    AWAITING_EMAIL_VERIFICATION = "awaiting_email_verification"
    EMAIL_VERIFIED = "email_verified"
    AUTHENTICATED = "authenticated"
    FAILED = "failed"


@dataclass
class AuthCredentials:
    """User authentication credentials."""
    email: str
    password: Optional[str] = None
    user_id: Optional[str] = None  # For email OTP extraction

    # State tracking
    state: AuthState = AuthState.NOT_STARTED
    error_message: Optional[str] = None

    # OTP tracking
    last_otp: Optional[str] = None
    verification_link: Optional[str] = None


class AuthHandler:
    """
    Handles authentication flows for form filling.

    Integrates with browser-use Agent via custom tools.
    """

    def __init__(self, credentials: AuthCredentials):
        """
        Initialize AuthHandler.

        Args:
            credentials: AuthCredentials with email/password
        """
        self.credentials = credentials
        self._auth_completed = asyncio.Event()

    @property
    def is_authenticated(self) -> bool:
        return self.credentials.state == AuthState.AUTHENTICATED

    def get_email(self) -> str:
        """Get the email for sign-in."""
        return self.credentials.email

    def get_password(self) -> Optional[str]:
        """Get the password for sign-in."""
        return self.credentials.password

    def mark_authenticated(self) -> None:
        """Mark authentication as successful."""
        self.credentials.state = AuthState.AUTHENTICATED
        self._auth_completed.set()
        logger.info("✅ Authentication successful")

    def mark_failed(self, error: str) -> None:
        """Mark authentication as failed."""
        self.credentials.state = AuthState.FAILED
        self.credentials.error_message = error
        logger.error(f"❌ Authentication failed: {error}")


def create_auth_tools(auth_handler: AuthHandler, email_reader=None):
    """
    Create browser-use tools for authentication.

    Args:
        auth_handler: AuthHandler instance with credentials
        email_reader: Optional EmailReaderService for OTP/link extraction

    Returns:
        Tools instance with auth actions
    """
    from browser_use import Tools
    from browser_use.agent.views import ActionResult

    tools = Tools()

    @tools.action(
        description="""Get the email address for signing in.
        Use this when you encounter a login/sign-in page that asks for email.
        Returns the user's email address to fill in the email field."""
    )
    def get_sign_in_email() -> ActionResult:
        """Get email for sign-in."""
        email = auth_handler.get_email()
        logger.info(f"📧 Providing email for sign-in: {email}")
        auth_handler.credentials.state = AuthState.EMAIL_ENTERED
        return ActionResult(
            extracted_content=email,
            include_in_memory=True
        )

    @tools.action(
        description="""Get the password for signing in.
        Use this when you encounter a login page that asks for password.
        Returns the user's password or empty string if not available."""
    )
    def get_sign_in_password() -> ActionResult:
        """Get password for sign-in."""
        password = auth_handler.get_password()
        if password:
            logger.info("🔑 Providing password for sign-in")
            auth_handler.credentials.state = AuthState.PASSWORD_ENTERED
            return ActionResult(
                extracted_content=password,
                include_in_memory=False  # Don't log password
            )
        else:
            return ActionResult(
                extracted_content="",
                error="No password configured"
            )

    @tools.action(
        description="""Mark authentication as successful.
        Call this after successfully signing in (seeing dashboard, profile, or main page).
        This confirms the login was successful."""
    )
    def mark_auth_success() -> ActionResult:
        """Mark authentication complete."""
        auth_handler.mark_authenticated()
        return ActionResult(
            extracted_content="Authentication successful",
            include_in_memory=True
        )

    @tools.action(
        description="""Check if we're on a sign-in/login page.
        Analyzes the current page to detect if it's a login page.
        Returns 'yes' if login page detected, 'no' otherwise."""
    )
    def detect_login_page(page_title: str, visible_text: str) -> ActionResult:
        """Detect if current page is a login page."""
        login_indicators = [
            'sign in', 'login', 'log in', 'signin',
            'email address', 'enter your email',
            'password', 'forgot password',
            'create account', 'register',
            'sso', 'single sign-on',
            'continue with google', 'continue with microsoft'
        ]

        combined_text = f"{page_title} {visible_text}".lower()

        is_login = any(indicator in combined_text for indicator in login_indicators)

        result = "yes" if is_login else "no"
        logger.info(f"🔍 Login page detection: {result}")

        return ActionResult(
            extracted_content=result,
            include_in_memory=True
        )

    # OTP and verification tools (only add if email_reader is provided)
    if email_reader and auth_handler.credentials.user_id:

        @tools.action(
            description="""Fetch OTP code from recent emails during authentication.
            Use this when the login flow asks for a verification code or OTP that was sent via email.
            Searches recent emails (last 30 minutes) for OTP patterns.
            Optionally filter by sender email (e.g., "noreply@company.com") or subject keywords."""
        )
        async def fetch_auth_otp(
            sender_contains: str = "",
            subject_contains: str = "",
            otp_length: int = 6
        ) -> ActionResult:
            """Fetch OTP from recent emails during authentication."""
            try:
                logger.info(f"🔐 Fetching OTP from emails (auth flow)")
                logger.info(f"   Sender filter: {sender_contains or 'none'}")
                logger.info(f"   Subject filter: {subject_contains or 'none'}")
                logger.info(f"   OTP length: {otp_length}")

                # Update state to awaiting OTP
                auth_handler.credentials.state = AuthState.AWAITING_OTP

                # Fetch OTP from emails with retry logic (3 attempts with exponential backoff)
                otp = await email_reader.find_otp_with_retry(
                    user_id=auth_handler.credentials.user_id,
                    sender_contains=sender_contains if sender_contains else None,
                    subject_contains=subject_contains if subject_contains else None,
                    max_emails=20,
                    otp_length=otp_length,
                    max_attempts=3
                )

                if otp:
                    logger.info(f"✅ OTP found: {otp}")
                    auth_handler.credentials.last_otp = otp
                    auth_handler.credentials.state = AuthState.OTP_ENTERED
                    return ActionResult(
                        extracted_content=f"OTP_FOUND: {otp}\n\nUse this code to fill the verification/OTP field.",
                        include_in_memory=False  # Don't log OTP in memory
                    )
                else:
                    error_msg = "OTP_NOT_FOUND: No OTP found in recent emails. Try waiting a few seconds and checking again."
                    logger.warning(f"⚠️ {error_msg}")
                    return ActionResult(
                        error=error_msg
                    )

            except Exception as e:
                error_msg = f"OTP_FETCH_ERROR: Failed to fetch OTP - {str(e)}"
                logger.error(f"❌ {error_msg}")
                auth_handler.mark_failed(error_msg)
                return ActionResult(error=error_msg)

        @tools.action(
            description="""Fetch verification link from recent emails during authentication.
            Use this when the login flow requires clicking a verification link sent via email.
            Searches recent emails (last 30 minutes) for verification/confirmation links.
            Returns the URL to navigate to. Optionally filter by sender or subject."""
        )
        async def fetch_auth_verification_link(
            sender_contains: str = "",
            subject_contains: str = "",
            link_contains: str = ""
        ) -> ActionResult:
            """Fetch verification link from emails during authentication."""
            try:
                logger.info(f"🔗 Fetching verification link from emails (auth flow)")
                logger.info(f"   Sender filter: {sender_contains or 'none'}")
                logger.info(f"   Subject filter: {subject_contains or 'none'}")
                logger.info(f"   Link filter: {link_contains or 'none'}")

                # Update state to awaiting email verification
                auth_handler.credentials.state = AuthState.AWAITING_EMAIL_VERIFICATION

                # Fetch verification link from emails
                link = await email_reader.find_verification_link(
                    user_id=auth_handler.credentials.user_id,
                    sender_contains=sender_contains if sender_contains else None,
                    subject_contains=subject_contains if subject_contains else None,
                    link_contains=link_contains if link_contains else None,
                    max_emails=10
                )

                if link:
                    logger.info(f"✅ Verification link found: {link}")
                    auth_handler.credentials.verification_link = link
                    auth_handler.credentials.state = AuthState.EMAIL_VERIFIED
                    return ActionResult(
                        extracted_content=f"VERIFICATION_LINK_FOUND: {link}\n\nNavigate to this URL to complete email verification.",
                        include_in_memory=True
                    )
                else:
                    error_msg = "VERIFICATION_LINK_NOT_FOUND: No verification link found in recent emails. Try waiting a few seconds and checking again."
                    logger.warning(f"⚠️ {error_msg}")
                    return ActionResult(
                        error=error_msg
                    )

            except Exception as e:
                error_msg = f"VERIFICATION_LINK_FETCH_ERROR: Failed to fetch verification link - {str(e)}"
                logger.error(f"❌ {error_msg}")
                auth_handler.mark_failed(error_msg)
                return ActionResult(error=error_msg)

        @tools.action(
            description="""Check recent emails for any verification-related messages.
            Use this to see what emails have arrived recently (useful for debugging auth issues).
            Returns a summary of the last 5 emails with sender, subject, and snippet."""
        )
        async def check_auth_emails() -> ActionResult:
            """Check recent emails during authentication."""
            try:
                logger.info("📧 Checking recent emails (auth flow)")

                # Fetch email summary
                summary = await email_reader.get_email_summary(
                    user_id=auth_handler.credentials.user_id,
                    max_results=5
                )

                if summary:
                    result_lines = ["RECENT_EMAILS:\n"]
                    for i, email in enumerate(summary, 1):
                        result_lines.append(f"{i}. From: {email['sender']}")
                        result_lines.append(f"   Subject: {email['subject']}")
                        result_lines.append(f"   Snippet: {email['snippet']}\n")

                    result = "\n".join(result_lines)
                    logger.info(f"✅ Found {len(summary)} recent emails")
                    return ActionResult(
                        extracted_content=result,
                        include_in_memory=True
                    )
                else:
                    return ActionResult(
                        extracted_content="NO_RECENT_EMAILS: No emails found in the inbox.",
                        include_in_memory=True
                    )

            except Exception as e:
                error_msg = f"EMAIL_CHECK_ERROR: Failed to check emails - {str(e)}"
                logger.error(f"❌ {error_msg}")
                return ActionResult(error=error_msg)

    return tools

