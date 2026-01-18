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
    AUTHENTICATED = "authenticated"
    FAILED = "failed"


@dataclass
class AuthCredentials:
    """User authentication credentials."""
    email: str
    password: Optional[str] = None

    # State tracking
    state: AuthState = AuthState.NOT_STARTED
    error_message: Optional[str] = None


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


def create_auth_tools(auth_handler: AuthHandler):
    """
    Create browser-use tools for authentication.

    Args:
        auth_handler: AuthHandler instance with credentials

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

    return tools

