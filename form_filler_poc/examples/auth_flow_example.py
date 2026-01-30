"""
Example: Using Authentication Tools with OTP and Email Verification

This example demonstrates how the agent handles authentication flows with:
1. Email/password login
2. OTP verification from email
3. Email verification link clicking

The tools are automatically invoked by the browser-use agent when it detects
login pages and verification requirements.
"""

import asyncio
import logging
from form_filler_poc.services.integrated_form_filler import IntegratedFormFiller

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def example_auth_with_otp():
    """
    Example: Login flow with OTP verification.

    Scenario:
    1. Navigate to a site that requires login
    2. Agent enters email/password using auth tools
    3. Site sends OTP via email
    4. Agent fetches OTP from email and enters it
    5. Continues with form filling
    """

    # Initialize form filler with authentication
    filler = IntegratedFormFiller(
        user_id="user123",
        job_id="job456",
        auth_email="user@example.com",  # Email for login
        auth_password="password123",     # Password for login
        headless=False
    )

    # The agent will automatically use these tools during the form filling:
    # 1. get_sign_in_email() - Gets email for login field
    # 2. get_sign_in_password() - Gets password for password field
    # 3. fetch_auth_otp() - Fetches OTP from recent emails when needed
    # 4. mark_auth_success() - Marks authentication as complete

    result = await filler.fill_form(
        url="https://example.com/apply",
        max_steps=50
    )

    logger.info(f"Form filling result: {result}")


async def example_auth_with_email_verification():
    """
    Example: Login flow with email verification link.

    Scenario:
    1. Navigate to a site that requires login
    2. Agent enters email/password
    3. Site sends verification link via email
    4. Agent fetches the link and navigates to it
    5. Continues with form filling
    """

    filler = IntegratedFormFiller(
        user_id="user123",
        job_id="job456",
        auth_email="user@example.com",
        auth_password="password123",
        headless=False
    )

    # The agent will automatically use these tools:
    # 1. get_sign_in_email() - Gets email for login
    # 2. get_sign_in_password() - Gets password for password
    # 3. fetch_auth_verification_link() - Fetches verification link from emails
    #    - The agent will then navigate to this link automatically
    # 4. mark_auth_success() - Marks authentication as complete

    result = await filler.fill_form(
        url="https://example.com/apply",
        max_steps=50
    )

    logger.info(f"Form filling result: {result}")


# Tool descriptions that the agent sees:
TOOL_DESCRIPTIONS = """
Authentication Tools Available to Agent:
=========================================

1. get_sign_in_email()
   - Description: Get the email address for signing in.
   - Usage: When you encounter a login/sign-in page that asks for email
   - Returns: The user's email address to fill in the email field

2. get_sign_in_password()
   - Description: Get the password for signing in.
   - Usage: When you encounter a login page that asks for password
   - Returns: The user's password

3. fetch_auth_otp(sender_contains="", subject_contains="", otp_length=6)
   - Description: Fetch OTP code from recent emails during authentication.
   - Usage: When the login flow asks for a verification code/OTP sent via email
   - Parameters:
     * sender_contains: Filter by sender email (e.g., "noreply@company.com")
     * subject_contains: Filter by subject keywords (e.g., "verification")
     * otp_length: Expected OTP length (default: 6 digits)
   - Returns: The OTP code if found
   - Example: fetch_auth_otp(sender_contains="noreply", otp_length=6)

4. fetch_auth_verification_link(sender_contains="", subject_contains="", link_contains="")
   - Description: Fetch verification link from recent emails during authentication.
   - Usage: When the login flow requires clicking a verification link sent via email
   - Parameters:
     * sender_contains: Filter by sender email
     * subject_contains: Filter by subject keywords
     * link_contains: Filter links containing specific text
   - Returns: The verification URL to navigate to
   - Example: fetch_auth_verification_link(sender_contains="verify@company.com")

5. check_auth_emails()
   - Description: Check recent emails for any verification-related messages.
   - Usage: See what emails have arrived (useful for debugging)
   - Returns: Summary of last 5 emails with sender, subject, and snippet

6. mark_auth_success()
   - Description: Mark authentication as successful.
   - Usage: After successfully signing in (seeing dashboard, profile, or main page)
   - Returns: Confirmation that authentication is complete

7. detect_login_page(page_title, visible_text)
   - Description: Check if we're on a sign-in/login page.
   - Usage: Detect if current page is a login page
   - Returns: 'yes' if login page detected, 'no' otherwise
"""


# Example agent behavior flow:
AGENT_FLOW_EXAMPLE = """
Example Agent Behavior During Auth Flow:
=========================================

Scenario: Job application with email/password login + OTP verification

1. Agent navigates to job application URL
   → detect_login_page() returns 'yes'

2. Agent sees email field
   → get_sign_in_email() returns "user@example.com"
   → Agent fills email field

3. Agent sees password field
   → get_sign_in_password() returns password
   → Agent fills password field
   → Agent clicks "Sign In"

4. Page shows "Enter verification code sent to your email"
   → Agent recognizes OTP is needed
   → fetch_auth_otp(sender_contains="noreply@company.com", otp_length=6)
   → Returns: "123456"
   → Agent fills OTP field with "123456"
   → Agent clicks "Verify"

5. Successfully authenticated, sees dashboard
   → mark_auth_success() confirms completion
   → Agent proceeds with form filling

Alternative Flow (Email Verification Link):
===========================================

4. Page shows "Click the verification link sent to your email"
   → Agent recognizes verification link is needed
   → fetch_auth_verification_link(sender_contains="verify@company.com")
   → Returns: "https://company.com/verify?token=abc123"
   → Agent navigates to this URL

5. Email verified, redirected to application form
   → mark_auth_success() confirms completion
   → Agent proceeds with form filling
"""


if __name__ == "__main__":
    print(TOOL_DESCRIPTIONS)
    print("\n")
    print(AGENT_FLOW_EXAMPLE)

    # Run examples (uncomment to test)
    # asyncio.run(example_auth_with_otp())
    # asyncio.run(example_auth_with_email_verification())
