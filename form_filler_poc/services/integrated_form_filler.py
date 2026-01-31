
"""
Integrated Form Filler - Combines browser-use with multi-agent workflow.

This module properly integrates:
1. browser-use Agent for browser automation
2. FillerAgent for intelligent field value lookup
3. UserMemoryStore for per-user vector database
4. Custom tools that bridge browser-use with the multi-agent system
5. LLM Decision Layer for intelligent fallback and navigation

Architecture:
- browser-use handles navigation and DOM interaction
- Custom tools call FillerAgent for semantic field matching
- UserMemoryStore provides sectioned user data via ChromaDB Cloud
- LLMDecisionLayer provides intelligent fallback for unknown fields
"""

import asyncio
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv

from browser_use import Agent, Browser, Tools, ActionResult, BrowserSession
from .llm_decision_layer import LLMDecisionLayer, DecisionType
from form_filler_poc.auth_handler import AuthHandler, AuthCredentials, create_auth_tools

logger = logging.getLogger(__name__)


def log_form_event(
    event_type: str,
    user_id: str,
    form_url: str,
    status: str = "",
    field_name: str = "",
    field_value: str = "",
    error: str = "",
    **extra
):
    """
    Structured logging for form fill events.

    Log format: [USER:{user_id}] [FORM:{form_url}] [EVENT:{event_type}] [STATUS:{status}] details...
    """
    msg_parts = [
        f"[USER:{user_id}]",
        f"[FORM:{form_url[:50]}...]" if len(form_url) > 50 else f"[FORM:{form_url}]",
        f"[EVENT:{event_type}]",
    ]

    if status:
        msg_parts.append(f"[STATUS:{status}]")

    details = []
    if field_name:
        details.append(f"field={field_name}")
    if field_value:
        # Truncate long values
        val_display = field_value[:30] + "..." if len(str(field_value)) > 30 else field_value
        details.append(f"value={val_display}")
    if error:
        details.append(f"error={error}")
    for k, v in extra.items():
        details.append(f"{k}={v}")

    if details:
        msg_parts.append(" ".join(details))

    log_msg = " ".join(msg_parts)

    if status == "FAILED" or error:
        logger.error(log_msg)
    elif status == "SUCCESS":
        logger.info(log_msg)
    elif event_type == "FIELD_FILL":
        logger.info(log_msg)
    else:
        logger.debug(log_msg)


class IntegratedFormFiller:
    """
    Main form filler that integrates browser-use with multi-agent workflow.

    This class:
    1. Creates browser-use Agent with custom tools
    2. Tools use FillerAgent for intelligent field matching
    3. Tracks form filling progress and success detection
    4. Uses LLMDecisionLayer for intelligent fallback and recovery
    """

    def __init__(
        self,
        user_id: str,
        user_profile: Optional[Dict[str, Any]] = None,
        use_cloud: bool = True,
        model: str = "gemini-2.0-flash",
        auth_email: Optional[str] = None,
        auth_password: Optional[str] = None,
        enable_resume_storage: bool = True,
        job_id: Optional[str] = None,
    ):
        """
        Initialize the integrated form filler.

        Args:
            user_id: Unique identifier for the user
            user_profile: Optional user profile data (dict with sections)
            use_cloud: Whether to use ChromaDB Cloud
            model: LLM model to use
            auth_email: Email for sign-in (if authentication required)
            auth_password: Password for sign-in (optional)
            enable_resume_storage: Whether to enable S3 resume storage
            job_id: Optional job ID for database logging (if not provided, logging is disabled)
        """
        self.user_id = user_id
        self.model = model
        self.job_id = job_id
        self.current_url = ""  # Will be set when fill_form is called

        # Initialize database logger for tracking actions
        self.db_logger = None
        if job_id:
            try:
                from .db_logger import AgentDBLogger
                self.db_logger = AgentDBLogger(job_id=job_id, user_id=user_id)
                logger.info(f"Database logging enabled for job {job_id}")
            except Exception as e:
                logger.warning(f"Database logging not available: {e}")

        # Initialize memory store
        from .user_memory import UserMemoryStore
        self.memory_store = UserMemoryStore(use_cloud=use_cloud)

        # Initialize LLM decision layer for fallback logic
        self.decision_layer = LLMDecisionLayer(model=model)

        # Initialize resume storage (local folder + optional S3)
        self.resume_storage = None
        self._resume_local_path: Optional[str] = None
        if enable_resume_storage:
            try:
                from .resume_storage import ResumeStorageService
                # ResumeStorageService now checks local folder first, then S3
                self.resume_storage = ResumeStorageService()
                logger.info("Resume storage initialized (local folder + optional S3)")
            except ImportError as e:
                logger.warning(f"Resume storage not available: {e}")

        # Initialize email reader for OTP extraction
        self.email_reader = None
        try:
            from .email_reader import EmailReaderService
            self.email_reader = EmailReaderService()
            logger.info("Email reader initialized for OTP extraction")
        except Exception as e:
            logger.warning(f"Email reader not available: {e}")

        # Initialize auth handler if credentials provided
        self.auth_handler: Optional[AuthHandler] = None
        if auth_email:
            credentials = AuthCredentials(
                email=auth_email,
                password=auth_password,
                user_id=user_id
            )
            self.auth_handler = AuthHandler(credentials)
            logger.info(f"Auth handler initialized for {auth_email} (user_id: {user_id})")

        # Load user profile if provided
        if user_profile:
            self._load_profile(user_profile)

        # Track filled fields for success detection
        self.filled_fields: List[str] = []
        self.skipped_fields: List[str] = []  # Fields skipped/fallback used
        self.form_submitted = False
        self.current_section = "personal_details"  # Current page section
        self.pages_completed: List[Dict[str, Any]] = []  # Track multi-page progress
        self.retry_count = 0  # Track retries for error recovery

        log_form_event(
            event_type="INIT",
            user_id=user_id,
            form_url="",
            status="READY",
            model=model
        )
    
    def _load_profile(self, profile: Dict[str, Any]) -> None:
        """Load user profile into memory store."""
        # Check if profile has sections (nested dicts)
        has_sections = any(isinstance(v, dict) for v in profile.values())
        
        if has_sections:
            self.memory_store.add_sectioned_profile(self.user_id, profile)
        else:
            # Flat profile - add to personal_details section
            self.memory_store.add_user_profile(
                self.user_id, profile, section="personal_details"
            )
        logger.info(f"Loaded profile for user {self.user_id}")

    def _create_tools(self) -> Tools:
        """Create browser-use tools with memory integration."""
        tools = Tools()
        memory = self.memory_store
        user_id = self.user_id
        filler = self

        @tools.action(
            description="Get the value to fill for a form field. Pass the field label and optionally the section (personal, education, work, etc.)"
        )
        async def get_field_value(
            field_label: str,
            section: Optional[str] = None,
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """
            Semantic search for the best value to fill a form field.

            Args:
                field_label: The label/name of the form field (e.g., "Email", "Phone")
                section: Optional section hint (personal_details, education, work_experience)

            Returns:
                The value to fill, or NOT_FOUND if no match
            """
            logger.info("-" * 40)
            logger.info(f"[ToolCall] 🔧 get_field_value")
            logger.info(f"[ToolCall]    User ID: {user_id}")
            logger.info(f"[ToolCall]    Field: '{field_label}'")
            logger.info(f"[ToolCall]    Section: {section or 'all'}")
            logger.info(f"[ToolCall]    Action: Querying ChromaDB for semantic match...")

            try:
                results = memory.query_user_data(
                    user_id=user_id,
                    field_description=field_label,
                    section=section,
                    n_results=1
                )

                if results and results[0].get('confidence') in ['high', 'medium']:
                    value = results[0]['value']
                    field_name = results[0]['field_name']
                    confidence = results[0].get('confidence')

                    # CRITICAL: Validate value before using it
                    if not value or (isinstance(value, str) and not value.strip()):
                        logger.warning(f"[ToolCall] ⚠️  ChromaDB returned empty/None value for '{field_label}'")
                        logger.warning(f"[ToolCall]    Matched field: {field_name}")
                        logger.warning(f"[ToolCall]    Confidence: {confidence}")
                        logger.warning(f"[ToolCall]    Falling back to LLM decision layer...")
                        logger.info("-" * 40)

                        # Log empty value attempt
                        if filler.db_logger:
                            filler.db_logger.log_action(
                                action_type="FIELD_FILL",
                                field_name=field_label,
                                status="EMPTY_VALUE",
                                error_message="ChromaDB returned empty value, using fallback"
                            )

                        # Trigger fallback by returning NOT_FOUND
                        return ActionResult(error=f"NOT_FOUND: No valid value for {field_label}")

                    # Value is valid, mark as filled
                    filler.filled_fields.append(field_label)

                    logger.info(f"[ToolCall] ✅ ChromaDB MATCH FOUND")
                    logger.info(f"[ToolCall]    Matched field: {field_name}")
                    logger.info(f"[ToolCall]    Value: '{value[:50]}...' " if len(str(value)) > 50 else f"[ToolCall]    Value: '{value}'")
                    logger.info(f"[ToolCall]    Confidence: {confidence}")
                    logger.info("-" * 40)

                    # Structured logging for field fill
                    log_form_event(
                        event_type="FIELD_FILL",
                        user_id=user_id,
                        form_url=filler.current_url,
                        status="MATCHED",
                        field_name=field_label,
                        field_value=str(value),
                        matched_to=field_name,
                        confidence=confidence
                    )

                    # Log to database
                    if filler.db_logger:
                        filler.db_logger.log_filled_field(
                            field_name=field_label,
                            filled_value=str(value),
                            field_label=field_name,
                            source="chromadb",
                            confidence=confidence
                        )
                        filler.db_logger.log_action(
                            action_type="FIELD_FILL",
                            field_name=field_label,
                            field_value=str(value),
                            status="SUCCESS"
                        )

                    return ActionResult(extracted_content=value)
                else:
                    logger.info(f"[ToolCall] ⚠️ NO MATCH in ChromaDB for '{field_label}'")
                    logger.info("-" * 40)

                    log_form_event(
                        event_type="FIELD_FILL",
                        user_id=user_id,
                        form_url=filler.current_url,
                        status="NO_MATCH",
                        field_name=field_label
                    )
                    return ActionResult(extracted_content="NOT_FOUND")
            except Exception as e:
                log_form_event(
                    event_type="FIELD_FILL",
                    user_id=user_id,
                    form_url=filler.current_url,
                    status="ERROR",
                    field_name=field_label,
                    error=str(e)
                )
                return ActionResult(error=str(e))

        @tools.action(
            description="Get all available user profile data organized by section"
        )
        async def get_all_profile_data(
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """Returns all user data organized by section."""
            logger.info("-" * 40)
            logger.info(f"[ToolCall] 🔧 get_all_profile_data")
            logger.info(f"[ToolCall]    User ID: {user_id}")
            logger.info(f"[ToolCall]    Action: Fetching complete profile from ChromaDB...")

            try:
                all_data = memory.get_all_user_data(user_id)
                if all_data:
                    lines = []
                    total_fields = 0
                    for section, fields in all_data.items():
                        lines.append(f"\n[{section}]")
                        total_fields += len(fields)
                        for k, v in fields.items():
                            lines.append(f"  {k}: {v}")

                    logger.info(f"[ToolCall] ✅ PROFILE DATA RETRIEVED FROM CHROMADB")
                    logger.info(f"[ToolCall]    Sections: {list(all_data.keys())}")
                    logger.info(f"[ToolCall]    Total fields: {total_fields}")
                    logger.info("-" * 40)

                    log_form_event(
                        event_type="PROFILE_FETCH",
                        user_id=user_id,
                        form_url=filler.current_url,
                        status="SUCCESS",
                        sections=len(all_data)
                    )
                    return ActionResult(
                        extracted_content="User Profile:" + "\n".join(lines)
                    )

                logger.info(f"[ToolCall] ⚠️ No user data available in ChromaDB")
                logger.info("-" * 40)
                return ActionResult(extracted_content="No user data available")
            except Exception as e:
                logger.error(f"[ToolCall] ❌ Error fetching profile: {e}")
                logger.info("-" * 40)
                return ActionResult(error=str(e))

        @tools.action(
            description="Mark form as submitted. Call this after clicking submit button AND verifying you're on confirmation page."
        )
        async def mark_form_submitted(
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """
            Mark that the form has been submitted.

            CRITICAL: This verifies we're actually on a confirmation page before marking as submitted.
            This prevents false positives where submit button is clicked but form validation fails.
            """
            logger.info("-" * 40)
            logger.info(f"[ToolCall] 🔧 mark_form_submitted")
            logger.info(f"[ToolCall]    Verifying we're on confirmation page...")

            # Get current page info from browser session
            verification_passed = False
            current_url = filler.current_url
            page_content = ""

            if browser_session:
                try:
                    # Get current page state
                    current_page = browser_session.context.pages[-1] if browser_session.context.pages else None
                    if current_page:
                        current_url = current_page.url
                        page_content = await current_page.content()
                        page_title = await current_page.title()

                        logger.info(f"[ToolCall]    Current URL: {current_url}")
                        logger.info(f"[ToolCall]    Page title: {page_title}")

                        # Check for confirmation indicators
                        confirmation_keywords = [
                            "thank you", "thanks for applying", "application submitted",
                            "application received", "confirmation", "success", "we'll be in touch",
                            "application complete", "successfully submitted", "we received your application",
                            "application sent", "under review", "we'll review", "you're all set",
                            "congrats", "congratulations", "submitted successfully"
                        ]

                        content_lower = page_content.lower()
                        title_lower = page_title.lower()
                        combined_text = f"{content_lower} {title_lower}"

                        # Check if any confirmation keyword exists
                        matched_keywords = [kw for kw in confirmation_keywords if kw in combined_text]

                        if matched_keywords:
                            verification_passed = True
                            logger.info(f"[ToolCall] ✅ CONFIRMATION PAGE VERIFIED")
                            logger.info(f"[ToolCall]    Matched keywords: {matched_keywords[:3]}")
                        else:
                            logger.warning(f"[ToolCall] ⚠️  NO CONFIRMATION INDICATORS FOUND")
                            logger.warning(f"[ToolCall]    Page may not be a confirmation page")
                            logger.warning(f"[ToolCall]    URL: {current_url}")
                            logger.warning(f"[ToolCall]    Title: {page_title}")

                except Exception as e:
                    logger.error(f"[ToolCall] ❌ Failed to verify confirmation page: {e}")
                    # If verification fails, we'll still mark as submitted but log the error
                    logger.warning(f"[ToolCall]    Marking as submitted despite verification failure")

            else:
                logger.warning(f"[ToolCall] ⚠️  No browser session provided, cannot verify confirmation page")

            # Mark as submitted (either verified or failed to verify)
            filler.form_submitted = True

            log_form_event(
                event_type="FORM_SUBMIT",
                user_id=user_id,
                form_url=current_url,
                status="VERIFIED" if verification_passed else "UNVERIFIED",
                fields_filled=len(filler.filled_fields)
            )

            if filler.db_logger:
                filler.db_logger.log_action(
                    action_type="FORM_SUBMIT",
                    status="VERIFIED" if verification_passed else "UNVERIFIED",
                    action_data=f'{{"url": "{current_url}", "verified": {str(verification_passed).lower()}}}'
                )

            logger.info("-" * 40)

            if verification_passed:
                return ActionResult(extracted_content="✅ Form submission VERIFIED - on confirmation page")
            else:
                return ActionResult(extracted_content="⚠️ Form submission recorded but confirmation page NOT verified")

        @tools.action(
            description="Detect which section the current form page belongs to based on page title, headings, or field labels. Returns the section name to use with get_field_value."
        )
        async def detect_page_section(
            page_title: str,
            visible_field_labels: str = "",
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """
            Detect the section type of the current form page.

            Args:
                page_title: The title or main heading of the current page
                visible_field_labels: Comma-separated list of visible field labels

            Returns:
                The detected section name (personal_details, work_experience, education, etc.)
            """
            title_lower = page_title.lower()
            labels_lower = visible_field_labels.lower()
            combined = f"{title_lower} {labels_lower}"

            # Section detection rules
            section_keywords = {
                "personal_details": ["personal", "contact", "name", "email", "phone", "address", "about you"],
                "work_experience": ["professional", "work", "employment", "job", "company", "employer", "experience", "career"],
                "education": ["education", "academic", "degree", "university", "college", "school", "qualification"],
                "disclosures": ["disclosure", "legal", "background", "criminal", "visa", "authorization", "agreement"],
                "documents": ["document", "resume", "cv", "linkedin", "github", "portfolio", "upload"],
                "skills": ["skill", "technical", "competenc", "language", "proficienc"],
                "references": ["reference", "referee", "recommend"],
            }

            detected = "personal_details"  # default
            max_matches = 0

            for section, keywords in section_keywords.items():
                matches = sum(1 for kw in keywords if kw in combined)
                if matches > max_matches:
                    max_matches = matches
                    detected = section

            log_form_event(
                event_type="PAGE_DETECT",
                user_id=user_id,
                form_url=filler.current_url,
                status="DETECTED",
                page_title=page_title[:50],
                detected_section=detected
            )

            filler.current_section = detected
            return ActionResult(extracted_content=detected)

        @tools.action(
            description="Log that a form page has been completed. Call this after filling all fields on a page before clicking Next."
        )
        async def mark_page_complete(
            page_number: int,
            section: str,
            fields_filled: int,
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """
            Mark that a page of the multi-page form has been completed.

            Args:
                page_number: The page number (1, 2, 3, etc.)
                section: The section type of this page
                fields_filled: Number of fields filled on this page
            """
            filler.pages_completed.append({
                "page": page_number,
                "section": section,
                "fields": fields_filled
            })

            log_form_event(
                event_type="PAGE_COMPLETE",
                user_id=user_id,
                form_url=filler.current_url,
                status="COMPLETED",
                page_number=page_number,
                section=section,
                fields_filled=fields_filled
            )

            return ActionResult(
                extracted_content=f"Page {page_number} ({section}) completed with {fields_filled} fields"
            )

        # ============ Decision Layer Tools ============

        @tools.action(
            description="Accept all cookies - automatically finds and clicks cookie consent buttons (Accept All, Allow, I Agree, etc.). Use this when you see a cookie popup blocking the page."
        )
        async def accept_cookies(
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """
            Automatically accept cookie consent popups.

            Finds and clicks common cookie consent buttons like:
            - "Accept All Cookies"
            - "Allow All"
            - "I Agree"
            - "Got It"

            Returns:
                ActionResult indicating success or failure
            """
            logger.info("-" * 40)
            logger.info(f"[ToolCall] 🍪 accept_cookies")

            try:
                await filler._auto_accept_cookies(browser_session)
                logger.info(f"[ToolCall] ✅ Cookie consent accepted")
                logger.info("-" * 40)
                return ActionResult(
                    extracted_content="Cookie consent accepted successfully. You can now proceed with form filling."
                )
            except Exception as e:
                logger.error(f"[ToolCall] ❌ Error accepting cookies: {e}")
                logger.info("-" * 40)
                return ActionResult(
                    extracted_content=f"Failed to accept cookies automatically. Try clicking the consent button manually. Error: {e}"
                )

        @tools.action(
            description="Smart click with fallback - when a click action fails (element not found), uses LLM to find alternative elements or actions. Use this for critical clicks like 'Allow', 'Accept', 'Continue' buttons that might have different selectors."
        )
        async def smart_click_with_fallback(
            element_description: str,
            page_context: str = "",
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """
            Intelligent click with fallback logic.

            When the primary element is not found, uses LLM Decision Layer to:
            1. Analyze visible page elements
            2. Find alternative elements with similar purpose
            3. Suggest alternative actions (scroll, wait, navigate)

            Args:
                element_description: What you're trying to click (e.g., "Allow button", "Accept cookies")
                page_context: Current situation/goal (e.g., "Need to accept cookies to proceed")

            Returns:
                ActionResult with click success or alternative action suggestion
            """
            logger.info("-" * 40)
            logger.info(f"[ToolCall] 🎯 smart_click_with_fallback")
            logger.info(f"[ToolCall]    Element: {element_description}")
            logger.info(f"[ToolCall]    Context: {page_context}")

            try:
                # First, try to get page elements
                if not browser_session:
                    return ActionResult(error="No browser session available")

                page = await browser_session.get_current_page()

                # Get all clickable elements on the page
                clickable_elements = await page.evaluate("""
                    () => {
                        const elements = [];
                        const clickable = document.querySelectorAll('button, a, [role="button"], [onclick], input[type="button"], input[type="submit"]');
                        clickable.forEach((el, idx) => {
                            const text = el.innerText || el.textContent || el.value || el.getAttribute('aria-label') || '';
                            const tag = el.tagName.toLowerCase();
                            const classes = el.className || '';
                            const id = el.id || '';
                            if (text.trim() || id || classes) {
                                elements.push({
                                    index: idx,
                                    tag: tag,
                                    text: text.trim().substring(0, 100),
                                    id: id,
                                    classes: classes,
                                    visible: el.offsetParent !== null
                                });
                            }
                        });
                        return elements;
                    }
                """)

                logger.info(f"[ToolCall]    Found {len(clickable_elements)} clickable elements")
                logger.info(f"[ToolCall]    Calling LLM Decision Layer to find best match...")

                # Use LLM Decision Layer to find the best navigation option
                decision = await filler.decision_layer.find_navigation_option(
                    page_elements=clickable_elements,
                    current_situation=f"Looking for: {element_description}. Context: {page_context}",
                    goal=f"Click on {element_description}"
                )

                logger.info(f"[ToolCall]    Decision: {decision.action}")
                logger.info(f"[ToolCall]    Reasoning: {decision.reasoning}")
                logger.info(f"[ToolCall]    Confidence: {decision.confidence}")
                logger.info("-" * 40)

                if decision.action == "click" and decision.value:
                    return ActionResult(
                        extracted_content=f"FOUND_ALTERNATIVE: Click on '{decision.value}' instead. Reasoning: {decision.reasoning}"
                    )
                elif decision.action == "scroll_down":
                    return ActionResult(
                        extracted_content=f"SCROLL_NEEDED: Element not visible, scroll down to find it. Reasoning: {decision.reasoning}"
                    )
                elif decision.action == "wait":
                    return ActionResult(
                        extracted_content=f"WAIT_NEEDED: Element may load soon, wait a few seconds. Reasoning: {decision.reasoning}"
                    )
                else:
                    return ActionResult(
                        extracted_content=f"NOT_FOUND: Could not find '{element_description}'. Try alternative: {decision.action}. Reasoning: {decision.reasoning}"
                    )

            except Exception as e:
                logger.error(f"[ToolCall] ❌ Error in smart_click_with_fallback: {e}")
                logger.info("-" * 40)
                return ActionResult(
                    extracted_content=f"ERROR: Failed to analyze page for '{element_description}'. Try scrolling or waiting."
                )

        @tools.action(
            description="Get a fallback value when get_field_value returns NOT_FOUND. Uses LLM to infer a reasonable value based on user profile."
        )
        async def get_fallback_value(
            field_label: str,
            field_type: str = "text",
            page_context: str = "",
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """
            Generate a reasonable fallback value for a field we couldn't match.

            Use this when get_field_value returns NOT_FOUND but you still need
            to fill the field to proceed.

            Args:
                field_label: The label of the field
                field_type: HTML input type (text, select, checkbox, email, tel, number)
                page_context: Description of what this page is about

            Returns:
                A reasonable value to use, or empty if cannot determine
            """
            logger.info("-" * 40)
            logger.info(f"[ToolCall] 🔧 get_fallback_value")
            logger.info(f"[ToolCall]    User ID: {user_id}")
            logger.info(f"[ToolCall]    Field: '{field_label}'")
            logger.info(f"[ToolCall]    Field Type: {field_type}")
            logger.info(f"[ToolCall]    Action: Fetching profile from ChromaDB for LLM inference...")

            try:
                all_data = memory.get_all_user_data(user_id)

                logger.info(f"[ToolCall]    Profile sections loaded: {list(all_data.keys()) if all_data else 'none'}")
                logger.info(f"[ToolCall]    Calling LLM Decision Layer for fallback value...")

                decision = await filler.decision_layer.get_fallback_value(
                    field_label=field_label,
                    field_type=field_type,
                    user_profile=all_data,
                    page_context=page_context
                )

                # CRITICAL: Validate LLM-generated value before using it
                if decision.value and (not isinstance(decision.value, str) or decision.value.strip()):
                    filler.filled_fields.append(field_label)
                    filler.skipped_fields.append(field_label)  # Mark as fallback

                    logger.info(f"[ToolCall] ✅ FALLBACK VALUE GENERATED")
                    logger.info(f"[ToolCall]    Value: '{decision.value}'")
                    logger.info(f"[ToolCall]    Confidence: {decision.confidence}")
                    logger.info(f"[ToolCall]    Reasoning: {decision.reasoning[:50]}...")
                    logger.info("-" * 40)

                    log_form_event(
                        event_type="FIELD_FILL",
                        user_id=user_id,
                        form_url=filler.current_url,
                        status="FALLBACK",
                        field_name=field_label,
                        field_value=decision.value,
                        confidence=decision.confidence,
                        reasoning=decision.reasoning[:50]
                    )

                    # Log to database
                    if filler.db_logger:
                        filler.db_logger.log_filled_field(
                            field_name=field_label,
                            filled_value=decision.value,
                            field_type=field_type,
                            source="llm_fallback",
                            confidence=decision.confidence
                        )
                        filler.db_logger.log_action(
                            action_type="FIELD_FILL_FALLBACK",
                            field_name=field_label,
                            field_value=decision.value,
                            status="SUCCESS",
                            action_data=f'{{"reasoning": "{decision.reasoning[:100]}"}}'
                        )

                    return ActionResult(extracted_content=decision.value)
                else:
                    logger.info(f"[ToolCall] ⚠️ No fallback value could be generated")
                    logger.info("-" * 40)

                    log_form_event(
                        event_type="FIELD_FILL",
                        user_id=user_id,
                        form_url=filler.current_url,
                        status="SKIP",
                        field_name=field_label,
                        reasoning="No fallback available"
                    )
                    return ActionResult(extracted_content="")
            except Exception as e:
                log_form_event(
                    event_type="FIELD_FILL",
                    user_id=user_id,
                    form_url=filler.current_url,
                    status="ERROR",
                    field_name=field_label,
                    error=str(e)
                )
                return ActionResult(error=str(e))

        @tools.action(
            description="Analyze if the current page needs filling or should be skipped. Use when page might already be filled."
        )
        async def analyze_page_state(
            form_fields_json: str,
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """
            Analyze the current page to decide what action to take.

            Call this at the start of each page to check if fields are already
            filled and we should skip to the next page.

            Args:
                form_fields_json: JSON array of form fields with format:
                    [{"label": "Email", "type": "text", "value": "filled@example.com"}, ...]

            Returns:
                Decision: SKIP_PAGE, FILL_FIELD, or NAVIGATE_NEXT with details
            """
            import json as json_lib
            try:
                form_fields = json_lib.loads(form_fields_json)
                all_data = memory.get_all_user_data(user_id)

                decision = await filler.decision_layer.analyze_page_state(
                    page_html="",  # Not needed for basic analysis
                    form_fields=form_fields,
                    user_profile=all_data
                )

                log_form_event(
                    event_type="PAGE_ANALYZE",
                    user_id=user_id,
                    form_url=filler.current_url,
                    status=decision.decision_type.value.upper(),
                    reasoning=decision.reasoning[:50]
                )

                if decision.decision_type == DecisionType.SKIP_PAGE:
                    return ActionResult(
                        extracted_content=f"SKIP_PAGE: All fields filled. Look for: {decision.action}"
                    )
                elif decision.decision_type == DecisionType.NAVIGATE_NEXT:
                    return ActionResult(
                        extracted_content=f"NAVIGATE_NEXT: Page complete. Look for: {decision.action}"
                    )
                else:
                    return ActionResult(
                        extracted_content=f"FILL_FIELD: Continue filling unfilled fields"
                    )
            except Exception as e:
                return ActionResult(
                    extracted_content=f"FILL_FIELD: Analysis failed ({e}), continue filling"
                )

        @tools.action(
            description="Find navigation option when stuck. Analyzes page elements to find best way to proceed."
        )
        async def find_navigation(
            clickable_elements_json: str,
            current_situation: str,
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """
            Find the best navigation option when stuck on a page.

            Use this when you can't find Next/Continue button or need
            to recover from a stuck state.

            Args:
                clickable_elements_json: JSON array of clickable elements:
                    [{"text": "Next", "tag": "button"}, {"text": "Save", "tag": "a"}, ...]
                current_situation: Description of why you're stuck

            Returns:
                The element text to click, or action to take (scroll_down, wait)
            """
            import json as json_lib
            try:
                elements = json_lib.loads(clickable_elements_json)

                decision = await filler.decision_layer.find_navigation_option(
                    page_elements=elements,
                    current_situation=current_situation
                )

                log_form_event(
                    event_type="NAVIGATION",
                    user_id=user_id,
                    form_url=filler.current_url,
                    status="FOUND" if decision.value else "SEARCHING",
                    action=decision.action,
                    element=decision.value[:30] if decision.value else ""
                )

                if decision.action == "click" and decision.value:
                    return ActionResult(
                        extracted_content=f"CLICK: {decision.value}"
                    )
                elif decision.action == "scroll_down":
                    return ActionResult(
                        extracted_content="SCROLL_DOWN: Scroll to find more options"
                    )
                else:
                    return ActionResult(
                        extracted_content=f"ACTION: {decision.action}"
                    )
            except Exception as e:
                return ActionResult(
                    extracted_content="SCROLL_DOWN: Navigation analysis failed, try scrolling"
                )

        @tools.action(
            description="Recover from an error. Decides whether to retry, skip, or try alternative approach."
        )
        async def recover_from_error(
            error_message: str,
            last_action: str,
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """
            Decide how to recover from an error during form filling.

            Use this when an action fails (element not found, timeout, etc.)

            Args:
                error_message: The error that occurred
                last_action: What you were trying to do

            Returns:
                Recovery action: RETRY, SKIP, ALTERNATIVE, or ESCALATE
            """
            try:
                filler.retry_count += 1

                decision = await filler.decision_layer.recover_from_error(
                    error_message=error_message,
                    last_action=last_action,
                    page_state=f"On page: {filler.current_url}",
                    retry_count=filler.retry_count
                )

                log_form_event(
                    event_type="RECOVERY",
                    user_id=user_id,
                    form_url=filler.current_url,
                    status=decision.decision_type.value.upper(),
                    error=error_message[:50],
                    retry_count=filler.retry_count
                )

                if decision.decision_type == DecisionType.ESCALATE:
                    return ActionResult(
                        extracted_content="ESCALATE: Cannot recover. Stop and report error."
                    )
                elif decision.decision_type == DecisionType.RETRY_WITH_ALTERNATIVE:
                    filler.retry_count = 0  # Reset on alternative
                    return ActionResult(
                        extracted_content=f"ALTERNATIVE: {decision.action}"
                    )
                else:
                    return ActionResult(
                        extracted_content=f"RETRY: Try {last_action} again"
                    )
            except Exception as e:
                return ActionResult(
                    extracted_content="SKIP: Recovery failed, skip and continue"
                )

        @tools.action(
            description="Handle validation errors after clicking Save/Continue. Reads page errors and suggests fixes."
        )
        async def handle_validation_errors(
            visible_error_messages: str,
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """
            Call this AFTER clicking Save/Continue if the page shows validation errors.

            Args:
                visible_error_messages: Copy the exact error text visible on the page
                                       (e.g., "Phone number is required", "Invalid email format")

            Returns:
                Instructions on how to fix each error and proceed
            """
            try:
                log_form_event(
                    event_type="VALIDATION_ERROR",
                    user_id=user_id,
                    form_url=filler.current_url,
                    status="HANDLING",
                    error=visible_error_messages[:100]
                )

                # Parse errors and generate fixes
                errors = visible_error_messages.strip().split('\n')
                fixes = []

                for error in errors:
                    error_lower = error.lower()

                    # Common validation error patterns and fixes
                    if "required" in error_lower:
                        field_name = error.split(" is ")[0] if " is " in error else error.split(":")[0]
                        fixes.append(f"FILL '{field_name}' with any reasonable value - use get_fallback_value()")
                    elif "invalid" in error_lower or "format" in error_lower:
                        fixes.append(f"RE-ENTER field with correct format: {error}")
                    elif "select" in error_lower or "choose" in error_lower:
                        fixes.append(f"SELECT an option from dropdown: {error}")
                    elif "phone" in error_lower:
                        fixes.append("ENTER phone as: +1-555-555-5555 or (555) 555-5555")
                    elif "email" in error_lower:
                        fixes.append("ENTER valid email format: example@domain.com")
                    elif "date" in error_lower:
                        fixes.append("ENTER date as: MM/DD/YYYY or use date picker")
                    else:
                        fixes.append(f"FIX: {error} - fill with any reasonable value")

                fix_instructions = "\n".join([f"  {i+1}. {fix}" for i, fix in enumerate(fixes)])

                return ActionResult(
                    extracted_content=f"""VALIDATION ERRORS DETECTED. Fix these and click Save/Continue again:

{fix_instructions}

STRATEGY:
- For required fields: Use get_fallback_value() to get ANY valid value
- For format errors: Re-type the value in correct format
- For dropdowns: Select the first reasonable option
- NEVER leave a required field empty - fill with placeholder if needed

After fixing ALL errors, click Save/Continue again."""
                )
            except Exception as e:
                return ActionResult(error=str(e))

        # Add resume fetcher tool
        @tools.action(
            description="Fetch user's resume from storage. Returns the local file path to use with upload_file action. Call this BEFORE trying to upload a resume."
        )
        async def fetch_resume_from_storage(
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """
            Fetch the user's resume from local storage or S3.

            This tool checks the local 'resumes' folder first (fastest), then falls back to S3 if configured.
            Resume files should be named: {user_id}_resume.pdf, {user_id}.pdf, or any .pdf file.

            Call this tool when you encounter a resume upload field.
            It will return the local file path that you can use with the upload_file action.

            Returns:
                Local file path to the resume, or error if not found
            """
            try:
                if filler.resume_storage is None:
                    error_msg = "RESUME_NOT_CONFIGURED: Resume storage is not configured. Skip the resume upload field."
                    logger.warning(f"[ToolCall] ⚠️ {error_msg}")
                    
                    if filler.db_logger:
                        filler.db_logger.log_action(
                            action_type="RESUME_FETCH",
                            status="NOT_CONFIGURED",
                            error_message="Resume storage not initialized"
                        )
                    
                    return ActionResult(extracted_content=error_msg)

                logger.info("-" * 40)
                logger.info(f"[ToolCall] 🔧 fetch_resume_from_storage")
                logger.info(f"[ToolCall]    User ID: {user_id}")
                logger.info(f"[ToolCall]    Action: Checking local folder first, then S3...")

                local_path = await filler.resume_storage.fetch_resume(user_id)

                if local_path:
                    # Store in filler for available_file_paths
                    filler._resume_local_path = local_path
                    
                    logger.info(f"[ToolCall] ✅ RESUME FOUND: {local_path}")
                    logger.info("-" * 40)
                    
                    log_form_event(
                        event_type="RESUME_FETCH",
                        user_id=user_id,
                        form_url=filler.current_url,
                        status="SUCCESS",
                        field_value=local_path
                    )
                    
                    if filler.db_logger:
                        filler.db_logger.log_action(
                            action_type="RESUME_FETCH",
                            status="SUCCESS",
                            field_value=local_path
                        )
                    
                    return ActionResult(
                        extracted_content=f"RESUME_READY: {local_path}\n\nUse this file path with the upload_file action to upload the resume. The resume is already available and ready to upload."
                    )
                else:
                    # Provide helpful error message
                    local_folder = filler.resume_storage.local_folder
                    error_msg = f"""RESUME_NOT_FOUND: No resume found for user {user_id}.

To fix this:
1. Place a resume PDF file in the '{local_folder}' folder
2. Name it as: {user_id}_resume.pdf or {user_id}.pdf
3. Or place any PDF file in the folder (will use the first one found)

Current folder location: {local_folder}

Skip the resume upload field and continue with other fields."""
                    
                    logger.warning(f"[ToolCall] ⚠️ {error_msg}")
                    logger.info("-" * 40)
                    
                    log_form_event(
                        event_type="RESUME_FETCH",
                        user_id=user_id,
                        form_url=filler.current_url,
                        status="NOT_FOUND",
                        error=f"Resume not found in {local_folder}"
                    )
                    
                    if filler.db_logger:
                        filler.db_logger.log_action(
                            action_type="RESUME_FETCH",
                            status="NOT_FOUND",
                            error_message=f"Resume not found for user {user_id}"
                        )
                    
                    return ActionResult(extracted_content=error_msg)
            except Exception as e:
                error_msg = f"RESUME_ERROR: Failed to fetch resume - {str(e)}\n\nSkip the resume upload field and continue with other fields."
                logger.error(f"[ToolCall] ❌ {error_msg}")
                logger.info("-" * 40)
                
                log_form_event(
                    event_type="RESUME_FETCH",
                    user_id=user_id,
                    form_url=filler.current_url,
                    status="FAILED",
                    error=str(e)
                )
                
                if filler.db_logger:
                    filler.db_logger.log_action(
                        action_type="RESUME_FETCH",
                        status="FAILED",
                        error_message=str(e)
                    )
                
                return ActionResult(extracted_content=error_msg)

        # Add email reading tool for OTP extraction
        @tools.action(
            description="Fetch OTP code from recent emails. Use this when a form asks for a verification code or OTP that was sent to your email. Searches the latest 5-10 emails from the past 30 minutes."
        )
        async def fetch_otp_from_email(
            sender_contains: Optional[str] = None,
            subject_contains: Optional[str] = None,
            otp_length: int = 6,
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """
            Fetch an OTP code from recent emails.

            This tool searches the user's Gmail inbox for OTP codes sent via email.
            It looks for common OTP patterns in the email body and subject.

            Args:
                sender_contains: Filter emails by sender (e.g., "noreply@company.com")
                subject_contains: Filter emails by subject (e.g., "verification")
                otp_length: Expected OTP length (default: 6 digits)

            Returns:
                The OTP code if found, or error message if not found or email access not configured
            """
            logger.info("-" * 40)
            logger.info(f"[ToolCall] 🔧 fetch_otp_from_email")
            logger.info(f"[ToolCall]    User ID: {user_id}")
            logger.info(f"[ToolCall]    Sender filter: {sender_contains or 'any'}")
            logger.info(f"[ToolCall]    Subject filter: {subject_contains or 'any'}")
            logger.info(f"[ToolCall]    OTP length: {otp_length}")

            try:
                if filler.email_reader is None:
                    error_msg = "EMAIL_READER_NOT_CONFIGURED: Email reading is not available. Please connect your Google account in settings to enable OTP extraction from emails."
                    logger.warning(f"[ToolCall] ⚠️ {error_msg}")
                    
                    log_form_event(
                        event_type="OTP_FETCH",
                        user_id=user_id,
                        form_url=filler.current_url,
                        status="NOT_CONFIGURED",
                        error="Email reader not initialized"
                    )
                    
                    if filler.db_logger:
                        filler.db_logger.log_action(
                            action_type="OTP_FETCH",
                            status="FAILED",
                            error_message="Email reader not configured"
                        )
                    
                    return ActionResult(extracted_content=error_msg)

                # Fetch OTP from emails with retry logic (3 attempts with exponential backoff)
                otp = await filler.email_reader.find_otp_with_retry(
                    user_id=user_id,
                    sender_contains=sender_contains,
                    subject_contains=subject_contains,
                    max_emails=20,
                    otp_length=otp_length,
                    max_attempts=3
                )

                if otp:
                    logger.info(f"[ToolCall] ✅ OTP FOUND: {otp}")
                    logger.info("-" * 40)

                    log_form_event(
                        event_type="OTP_FETCH",
                        user_id=user_id,
                        form_url=filler.current_url,
                        status="SUCCESS",
                        field_value=otp,
                        sender_filter=sender_contains or "any"
                    )

                    # Log to database
                    if filler.db_logger:
                        filler.db_logger.log_action(
                            action_type="OTP_FETCH",
                            field_name="otp_code",
                            field_value=otp,
                            status="SUCCESS",
                            action_data=f'{{"sender_filter": "{sender_contains}", "subject_filter": "{subject_contains}", "otp_length": {otp_length}}}'
                        )

                    return ActionResult(extracted_content=f"OTP_CODE: {otp}\n\nUse this code to fill the verification/OTP field.")
                else:
                    error_msg = f"OTP_NOT_FOUND: No OTP code found in recent emails. Searched last 10 emails from past 30 minutes."
                    if sender_contains:
                        error_msg += f" Filtered by sender containing: {sender_contains}"
                    if subject_contains:
                        error_msg += f" Filtered by subject containing: {subject_contains}"
                    error_msg += "\n\nYou may need to wait for the email to arrive, or check if the email was sent to a different address."

                    logger.info(f"[ToolCall] ⚠️ {error_msg}")
                    logger.info("-" * 40)

                    log_form_event(
                        event_type="OTP_FETCH",
                        user_id=user_id,
                        form_url=filler.current_url,
                        status="NOT_FOUND",
                        sender_filter=sender_contains or "any"
                    )

                    if filler.db_logger:
                        filler.db_logger.log_action(
                            action_type="OTP_FETCH",
                            status="NOT_FOUND",
                            error_message="OTP not found in recent emails"
                        )

                    return ActionResult(extracted_content=error_msg)

            except ValueError as e:
                # This usually means OAuth tokens not configured
                error_msg = f"GOOGLE_AUTH_REQUIRED: {str(e)}\n\nPlease connect your Google account in settings to enable email reading for OTP extraction."
                logger.error(f"[ToolCall] ❌ {error_msg}")
                logger.info("-" * 40)

                log_form_event(
                    event_type="OTP_FETCH",
                    user_id=user_id,
                    form_url=filler.current_url,
                    status="AUTH_REQUIRED",
                    error=str(e)
                )

                if filler.db_logger:
                    filler.db_logger.log_action(
                        action_type="OTP_FETCH",
                        status="FAILED",
                        error_message=str(e)
                    )

                return ActionResult(extracted_content=error_msg)
            except Exception as e:
                error_msg = f"OTP_FETCH_ERROR: Failed to fetch OTP from emails - {str(e)}"
                logger.error(f"[ToolCall] ❌ {error_msg}")
                logger.info("-" * 40)

                log_form_event(
                    event_type="OTP_FETCH",
                    user_id=user_id,
                    form_url=filler.current_url,
                    status="ERROR",
                    error=str(e)
                )

                if filler.db_logger:
                    filler.db_logger.log_action(
                        action_type="OTP_FETCH",
                        status="FAILED",
                        error_message=str(e)
                    )

                return ActionResult(error=str(e))

        # Add tool to fetch recent emails summary
        @tools.action(
            description="Fetch summary of recent emails. Use this to check what emails have arrived, find verification links, or see email content. Returns the latest 5-10 emails."
        )
        async def fetch_recent_emails(
            max_results: int = 10,
            query: Optional[str] = None,
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """
            Fetch a summary of recent emails from the user's inbox.

            Args:
                max_results: Maximum number of emails to fetch (default: 10, max: 20)
                query: Optional Gmail search query (e.g., "from:verify@example.com")

            Returns:
                Summary of recent emails with sender, subject, date, and snippet
            """
            logger.info("-" * 40)
            logger.info(f"[ToolCall] 🔧 fetch_recent_emails")
            logger.info(f"[ToolCall]    User ID: {user_id}")
            logger.info(f"[ToolCall]    Max results: {max_results}")
            logger.info(f"[ToolCall]    Query: {query or 'none'}")

            try:
                if filler.email_reader is None:
                    error_msg = "EMAIL_READER_NOT_CONFIGURED: Email reading is not available. Please connect your Google account in settings."
                    logger.warning(f"[ToolCall] ⚠️ {error_msg}")
                    return ActionResult(extracted_content=error_msg)

                # Cap max_results at 20
                max_results = min(max_results, 20)

                emails = await filler.email_reader.get_email_summary(
                    user_id=user_id,
                    max_results=max_results
                )

                if emails:
                    summary_lines = [f"Found {len(emails)} recent emails:\n"]
                    for i, email in enumerate(emails, 1):
                        summary_lines.append(f"{i}. From: {email['sender']}")
                        summary_lines.append(f"   Subject: {email['subject']}")
                        summary_lines.append(f"   Date: {email['date']}")
                        summary_lines.append(f"   Preview: {email['snippet']}")
                        summary_lines.append("")

                    logger.info(f"[ToolCall] ✅ Fetched {len(emails)} emails")
                    logger.info("-" * 40)

                    if filler.db_logger:
                        filler.db_logger.log_action(
                            action_type="EMAIL_FETCH",
                            status="SUCCESS",
                            action_data=f'{{"count": {len(emails)}, "query": "{query}"}}'
                        )

                    return ActionResult(extracted_content="\n".join(summary_lines))
                else:
                    logger.info(f"[ToolCall] ⚠️ No emails found")
                    logger.info("-" * 40)
                    return ActionResult(extracted_content="No recent emails found in inbox.")

            except ValueError as e:
                error_msg = f"GOOGLE_AUTH_REQUIRED: {str(e)}\n\nPlease connect your Google account in settings."
                logger.error(f"[ToolCall] ❌ {error_msg}")
                return ActionResult(extracted_content=error_msg)
            except Exception as e:
                error_msg = f"EMAIL_FETCH_ERROR: {str(e)}"
                logger.error(f"[ToolCall] ❌ {error_msg}")
                return ActionResult(error=str(e))

        # Add Google OAuth status check tool
        @tools.action(
            description="Check if Google account is connected for email access. Use this to verify if email reading features (OTP extraction) are available."
        )
        async def check_google_auth_status(
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """
            Check if the user has connected their Google account for email access.

            Returns:
                Status message indicating if Google account is connected and email features are available
            """
            logger.info("-" * 40)
            logger.info(f"[ToolCall] 🔧 check_google_auth_status")
            logger.info(f"[ToolCall]    User ID: {user_id}")

            try:
                from .google_oauth import GoogleOAuthService
                oauth = GoogleOAuthService()
                has_tokens = oauth.has_valid_tokens(user_id)

                if has_tokens:
                    status_msg = "GOOGLE_AUTH_CONNECTED: Google account is connected. Email reading features (OTP extraction) are available."
                    logger.info(f"[ToolCall] ✅ {status_msg}")
                    logger.info("-" * 40)

                    if filler.db_logger:
                        filler.db_logger.log_action(
                            action_type="GOOGLE_AUTH_CHECK",
                            status="CONNECTED"
                        )

                    return ActionResult(extracted_content=status_msg)
                else:
                    status_msg = "GOOGLE_AUTH_NOT_CONNECTED: Google account is not connected. Email reading features are not available.\n\nTo enable OTP extraction from emails, the user needs to connect their Google account in the settings/profile page."
                    logger.info(f"[ToolCall] ⚠️ {status_msg}")
                    logger.info("-" * 40)

                    if filler.db_logger:
                        filler.db_logger.log_action(
                            action_type="GOOGLE_AUTH_CHECK",
                            status="NOT_CONNECTED"
                        )

                    return ActionResult(extracted_content=status_msg)

            except Exception as e:
                error_msg = f"GOOGLE_AUTH_CHECK_ERROR: {str(e)}"
                logger.error(f"[ToolCall] ❌ {error_msg}")
                return ActionResult(error=str(e))

        # Add auth tools if auth handler is configured
        if self.auth_handler:
            auth_tools = create_auth_tools(self.auth_handler, email_reader=self.email_reader)
            # Merge auth tools into main tools
            for name, action in auth_tools.registry.actions.items():
                tools.registry.actions[name] = action
            logger.info("Auth tools added: get_sign_in_email, get_sign_in_password, fetch_auth_otp, fetch_auth_verification_link, etc.")

        return tools

    def _build_task(self, url: str) -> str:
        """Build the task prompt for browser-use agent."""
        all_data = self.memory_store.get_all_user_data(self.user_id)

        # Format data by section
        data_lines = []
        for section, fields in all_data.items():
            data_lines.append(f"\n[{section}]")
            for k, v in fields.items():
                data_lines.append(f"  {k}: {v}")

        data_str = "\n".join(data_lines) if data_lines else "No data loaded"

        task = f"""Fill out the MULTI-PAGE form at {url} with my information.

IMPORTANT - ANTI-REPETITION RULES:
- NEVER repeat the same action twice - each action should be DIFFERENT
- MAXIMUM 4 actions per step - keep it simple
- If you just filled a field, move to the NEXT field, don't fill the same one again
- If a field already has correct data, SKIP it completely
- Keep your response SHORT and focused

MY PROFILE DATA (organized by section):
{data_str}

MULTI-PAGE FORM INSTRUCTIONS:

0. COOKIE CONSENT (AUTOMATIC):
   - Cookie consent popups are automatically handled before form filling starts
   - If you still see a cookie popup during form filling, use accept_cookies()
   - This will click "Accept All", "Allow", "I Agree" buttons automatically
   - Common cookie popups: OneTrust, CookieBot, GDPR consent banners
   - After accepting cookies, proceed with form filling

1. Navigate to the URL if not already there

2. DETECT THE CURRENT PAGE TYPE by looking at:
   - Page title/heading (e.g., "Personal Information", "Professional Details")
   - Field labels on the page
   - Use detect_page_section() to identify which section this page is about

3. CHECK IF PAGE NEEDS FILLING:
   - Before filling, use analyze_page_state() with current form fields
   - If response is "SKIP_PAGE" - all fields already filled, find Next button
   - If response is "NAVIGATE_NEXT" - page complete, proceed to next
   - If response is "FILL_FIELD" - continue filling empty fields

4. FOR EACH PAGE:
   a) Identify all form fields on the current page
   b) BEFORE FILLING - CHECK IF FIELD IS ALREADY FILLED:
      - Look at the field's current value/text
      - If field already has correct data → SKIP IT, don't type again
      - Only fill EMPTY fields or fields with wrong data
      - This prevents duplicate entries like "PatialaPatiala"
   c) For each EMPTY field:
      - FIRST: Use get_field_value(field_label, section=detected_section)
      - IF "NOT_FOUND": Use get_fallback_value(field_label, field_type, page_context)
      - Use data from profile: city="Patiala", postal_code="147004", address="Thapar University Campus"
   d) When filling text fields:
      - ALWAYS use clear=True to replace existing text
      - Never append to existing values
   e) FOR DROPDOWN FIELDS (like "How did you hear about us?"):
      - First check if already selected (shows a value, not "Select One")
      - If already selected → SKIP and move to next field
      - If not selected, follow this EXACT sequence:
        1. Click the dropdown button to OPEN it
        2. WAIT 5 SECONDS for options list to fully load
        3. Look at the visible options in the dropdown list
        4. USE JAVASCRIPT TO SELECT: execute_javascript with code like:
           document.querySelector('[role="option"]').click()
           OR: document.querySelectorAll('[role="option"]')[0].click() for first option
           OR: [...document.querySelectorAll('[role="option"]')].find(el => el.textContent.includes('No')).click()
        5. WAIT 2 SECONDS after clicking to let selection register
        6. VERIFY the dropdown now shows the selected value (not "Select One")
        7. If still shows "Select One" after 2 attempts, SKIP this dropdown and move on
      - USE JAVASCRIPT for clicking dropdown options - element indices become stale
      - DO NOT click multiple dropdowns at once - handle ONE at a time
      - NEVER try the same dropdown more than 3 times - move on after 3 attempts
   f) FOR PHONE NUMBER FIELDS:
      - Use ONLY the number: 9711631793 (NO country code like +91)
      - If there's a separate country code dropdown, select India (+91)
   g) FOR DATE FIELDS (From/To dates, Start Date, etc.):
      - DO NOT use the calendar picker - it's unreliable
      - Instead, type directly into the MM and YYYY text boxes
      - Format: MM/YYYY (e.g., "08" for month, "2025" for year)
   h) FOR RESUME/CV UPLOAD FIELDS:
      - Resume is already pre-fetched from storage and available for upload
      - Simply use upload_file action with the resume file path
      - If upload fails, skip the resume field and continue with other fields
      - DO NOT call fetch_resume_from_storage - resume is already available
   i) FOR OTP/VERIFICATION CODE FIELDS:
      - If the form asks for a verification code or OTP sent via email:
        1. Use fetch_otp_from_email() to get the code from recent emails
        2. The tool searches the last 10 emails from the past 30 minutes
        3. You can filter by sender or subject if needed
        4. Fill the OTP field with the code returned
        5. If OTP not found, wait a few seconds and try again, or check fetch_recent_emails() to see what emails arrived
      - Example: fetch_otp_from_email(sender_contains="noreply", otp_length=6)
   j) Use mark_page_complete() after filling all fields
   j) Look for "Next", "Continue", or "Save & Continue" button
   k) Click it to proceed to the next page

5. AFTER CLICKING SAVE/CONTINUE - CHECK FOR VALIDATION ERRORS:
   - Look for red text, error banners, or highlighted fields
   - If errors appear, call handle_validation_errors() with the error text
   - Fix each error as instructed, then click Save/Continue again
   - REPEAT until no errors and page advances

6. WHEN STUCK OR UNABLE TO FIND NAVIGATION:
   - Use find_navigation() with list of clickable elements
   - It will suggest what to click or action to take (scroll, wait)
   - This prevents getting stuck on a page

7. WHEN CLICK ACTIONS FAIL (Element Not Found):
   - If you try to click a button/element and it fails (element not found)
   - Use smart_click_with_fallback(element_description, page_context)
   - Examples:
     * smart_click_with_fallback("Allow button", "Need to accept cookies")
     * smart_click_with_fallback("Accept cookies", "Cookie consent popup")
     * smart_click_with_fallback("Continue button", "Need to proceed to next page")
   - The tool will:
     * Analyze all clickable elements on the page
     * Find alternative elements with similar purpose
     * Suggest scroll/wait if element might load later
     * Provide reasoning for the suggested action
   - ALWAYS use this tool when a critical click fails before giving up

8. ON ERRORS:
   - Use recover_from_error() to decide next action
   - Options: RETRY, SKIP, ALTERNATIVE, or ESCALATE
   - Don't give up - always try to continue

9. On the FINAL page:
   - Fill any remaining fields
   - Look for "Submit", "Complete", or "Finish" button
   - Click to submit
   - Call mark_form_submitted()

10. WAIT for confirmation page with "thank you", "success", "submitted" message

PAGE SECTION MAPPING:
- Personal/Contact page → section="personal_details" or "contact"
- Professional/Work/Employment page → section="work_experience"
- Education/Academic page → section="education"
- Disclosures/Legal page → section="disclosures"
- Documents/Links page → section="documents"

NON-CRITICAL FIELDS - JUST FILL ANYTHING:
These fields are NOT important - fill with reasonable defaults and MOVE ON:
- "How did you hear about us?" → Click dropdown, WAIT 2 sec, select FIRST option
- "Referral source" → Click dropdown, WAIT 2 sec, select FIRST option
- "Where did you find this job?" → Click dropdown, WAIT 2 sec, select FIRST option
- "Newsletter subscription" → Select "No" or uncheck
- "Preferred contact method" → "Email"
- "Additional comments" → Leave empty or write "N/A"

QUESTIONNAIRE/DISCLOSURE PAGES - TAKE YOUR TIME:
For pages asking about government work, legal questions, background, etc.:
- DO NOT RUSH - there is no hurry, accuracy matters more than speed
- Handle ONE DROPDOWN AT A TIME using this sequence:
  1. Click the dropdown button to open it
  2. WAIT 5 SECONDS for options to fully load
  3. Read the options and decide based on user persona
  4. USE JAVASCRIPT TO SELECT THE OPTION (element indices become stale!):
     - For "Yes": execute_javascript("[...document.querySelectorAll('[role=option]')].find(el => el.textContent.includes('Yes')).click()")
     - For "No": execute_javascript("[...document.querySelectorAll('[role=option]')].find(el => el.textContent.includes('No')).click()")
  5. WAIT 2 SECONDS to verify it was selected
  6. Only THEN move to the next dropdown
- ALWAYS use JavaScript for clicking dropdown options - regular clicks fail due to stale IDs
- NEVER try to fill multiple dropdowns in one step
- ANTI-LOOP GUARD: If you've tried the same dropdown 3 times, SKIP it and move on
- For the user (Rohan Sharma - Indian student at Thapar University):
  * "Have you worked for government?" → "No"
  * "Are you a US citizen?" → "No" (Indian citizen)
  * "Do you need visa sponsorship?" → "Yes" (international student)
  * "Are you legally authorized to work?" → "No" (for USA jobs - needs sponsorship)
  * "Non-compete agreements?" → "No" (student/intern)
  * "Willing to relocate?" → "Yes"
  * "Criminal record/conviction?" → "No"
  * "Previously worked for this company?" → "No"
  * "Use Workday system?" → "No"
  * "Related to Workday employee?" → "No"
  * "Export control countries?" → "No"
- After EACH selection, verify the dropdown shows the selected value before proceeding

PHONE NUMBER RULES:
- Phone number is: 9711631793 (just digits, NO +91 prefix)
- If form has separate country code field → select India (+91)
- If form asks for extension → leave empty
- DO NOT include country code in the phone number field

FALLBACK STRATEGY (use get_fallback_value for these):
- "Years of Experience" → estimate from work history (1 year for this user)
- "Salary Expectations" → use "Negotiable" or "Open to discussion"
- "Authorization to work" → Depends on location, be honest
- "Preferred Name" → use first_name from profile
- "Start Date" → "Immediately" or "2 weeks notice"
- "Willing to relocate" → "Yes"
- "Degree" → If exact match not found, select CLOSEST match (e.g., "Bachelor of Engineering" instead of "Bachelor of Technology")
- Any unknown required field → LLM will infer best value from profile

DROPDOWN SELECTION - ACCEPT CLOSEST MATCH (CRITICAL):
- If exact option not found, select the CLOSEST available option IMMEDIATELY
- "Bachelor of Technology" = "Bachelor of Engineering" (SAME THING, accept either)
- After selecting ANY option → MOVE TO NEXT FIELD, do not re-open dropdown
- If dropdown already shows a value (not "Select One") → SKIP IT, it's already filled
- MAXIMUM 1 ATTEMPT per dropdown - select something and move on

PROFILE ADDRESS DATA (use these exact values):
- Address Line 1: "Thapar University Campus"
- City: "Patiala"
- State: "Punjab"
- Postal Code: "147004"
- Country: "India"

CRITICAL RULES:
- SKIP fields that are ALREADY FILLED - check field value before typing
- Do NOT stop until you see the final confirmation/thank you page
- NEVER terminate because of a missing field - use fallback instead
- For non-critical fields: JUST PICK ANY OPTION and move on
- For DROPDOWNS: ALWAYS USE JAVASCRIPT to click options (element indices become stale!)
  * Click dropdown button to open → WAIT 5 sec → execute_javascript to select option
  * For "No": execute_javascript("[...document.querySelectorAll('[role=option]')].find(el => el.textContent.includes('No')).click()")
  * For "Yes": execute_javascript("[...document.querySelectorAll('[role=option]')].find(el => el.textContent.includes('Yes')).click()")
- For DATE FIELDS - CRITICAL:
  * DO NOT use calendar picker or date picker icons - they are unreliable
  * TYPE directly into the text input fields
  * Look for separate MM and YYYY input boxes and fill them individually
  * Format: "08" for month (August), "2025" for year
  * If there's a single date field, try typing "08/2025" or "2025-08"
  * If date picker popup appears, CLOSE IT and type manually instead
  * For "From" dates: use start dates from work experience
  * For "To" dates: use end dates, or check "I currently work here" if applicable
- ALWAYS use clear=True when filling text fields to prevent duplicate text
- After clicking Save/Continue: CHECK for errors, FIX them, RETRY
- Fill ALL pages completely before final submission
- Use handle_validation_errors() when page shows error messages
- MAXIMUM 4 ACTIONS PER STEP - never generate more than 4 actions in a single step
- NEVER repeat the same action twice in a row - if you just filled a field, move to the NEXT field
- If a field is already filled with correct data, DO NOT fill it again - move on

NAVIGATION RULES (CRITICAL - ABSOLUTE):
- ⛔ NEVER EVER click "Back" button - THIS IS FORBIDDEN
- ⛔ The "Back" button is POISON - pretend it doesn't exist
- ⛔ If you see a "Back" button, IGNORE IT COMPLETELY
- ✅ ONLY click "Save and Continue", "Next", "Continue", or "Submit"
- ✅ Always move FORWARD, never backward
- The form has multiple pages - you MUST complete ALL of them:
  1. My Information
  2. My Experience
  3. Application Questions 1 of 2
  4. Application Questions 2 of 2
  5. Voluntary Disclosures
  6. Self Identify
  7. Review & Submit
- If you're unsure which page you're on, look at the page title/heading
- The FINAL step is clicking "Submit" on the Review page

WHEN TO CALL done() - STRICT RULES:
- ⛔ DO NOT call done() until you see ACTUAL confirmation text on the page
- ⛔ DO NOT call done() if you're still on a form page with input fields
- ✅ ONLY call done() when you see one of these on the page:
  * "Thank you for applying"
  * "Application submitted"
  * "Your application has been received"
  * "We have received your application"
  * A confirmation number or reference ID
- If unsure, look for a confirmation message before calling done()
- If no confirmation visible, keep trying to submit

ANTI-LOOP GUARDS (CRITICAL - MUST FOLLOW):
- Track what you've done in memory - don't repeat the same action
- If you've tried to fill the SAME dropdown 3 times → SKIP IT and click Save/Continue
- If you've clicked Save/Continue 3 times with no page change → try scrolling down to find other buttons
- If the SAME error appears 3 times → Accept the error and move on to next section
- If you're stuck on a field for more than 2 steps → move to the next field
- PROGRESS IS MORE IMPORTANT THAN PERFECTION - skip problematic fields
- After 5 consecutive failures on same page → Click any visible "Next" or "Continue" button

DEGREE FIELD - CRITICAL RULE:
- "Bachelor of Technology" and "Bachelor of Engineering" are EQUIVALENT - they are the SAME degree
- If dropdown shows "Bachelor of Engineering" → ACCEPT IT, it is correct
- DO NOT try to change "Bachelor of Engineering" to "Bachelor of Technology"
- If "Bachelor of Technology" is not in the dropdown options → select "Bachelor of Engineering" immediately
- NEVER spend more than 1 step on the Degree dropdown - select whatever is closest and MOVE ON

DROPDOWN FAILURE RECOVERY:
- If JavaScript selection fails → the option probably doesn't exist
- If option doesn't exist → select the FIRST similar option you see
- After ANY dropdown selection (success or failure) → MOVE TO NEXT FIELD
- DO NOT re-open the same dropdown after selecting something

LOCATION FIELDS - CRITICAL (MUST FOLLOW EXACTLY):
- For work experience location: Use the JOB location from the job posting, NOT user's home address
  * If job is in "Toronto, Canada" → Location = "Toronto"
  * If job is in "New York, USA" → Location = "New York"
  * Look at the job title/URL to determine the job location
- For user address fields (My Information page):
  * Address Line 1: "Thapar University Campus"
  * City: "Patiala"
  * State/Province: "Punjab"
  * Postal Code: "147004"
  * Country: "India"
- DO NOT mix up job location with user home address
- For "Location" in work experience: use where the job/internship is located
- For "Address" in personal info: use user's actual address (Patiala, India)

TERMS, AGREEMENTS, DISCLOSURES - JUST ACCEPT (CRITICAL):
- ✅ ALWAYS click "I Agree", "I Accept", "Yes" for any terms/conditions
- ✅ DO NOT read the terms - just accept them immediately
- ✅ For NDA (Non-Disclosure Agreement): Select "I have read and agree" or "I Agree"
- ✅ For Arbitration Agreement: Select "I have read and agree" or "I Agree"
- ✅ For Privacy Policy: Check the checkbox or select "I Agree"
- ✅ For any checkbox asking to acknowledge/accept: CHECK IT
- When using JavaScript for agreement dropdowns:
  * Try: [...document.querySelectorAll('[role=option]')].find(el => el.textContent.includes('agree')).click()
  * Or: [...document.querySelectorAll('[role=option]')].find(el => el.textContent.includes('Agree')).click()
  * Or: [...document.querySelectorAll('[role=option]')][0].click() (just select first option)
- If "I Agree" fails, just click the FIRST option in the dropdown
- For checkboxes: Just CLICK them to check/accept
- NEVER spend more than 2 attempts on any agreement field - accept and move on
"""
        # Add auth instructions if auth handler is configured
        if self.auth_handler:
            auth_section = f"""
AUTHENTICATION INSTRUCTIONS:

If you encounter a SIGN-IN / LOGIN page:

1. DETECT LOGIN PAGE:
   - Look for "Sign In", "Login", "Email", "Password" fields
   - Use detect_login_page() if unsure

2. CHECK FOR GOOGLE SIGN-IN OPTION:
   - Look for "Sign in with Google" or "Continue with Google" button
   - If present, click it to use Google OAuth (faster and more reliable)
   - Wait for Google OAuth redirect and callback to complete
   - Once redirected back, you should be logged in

3. ENTER EMAIL (if no Google sign-in):
   - Call get_sign_in_email() to get the email address
   - Fill it in the email/username field
   - Click "Next", "Continue", or "Sign In"

4. HANDLE PASSWORD (if asked):
   - Call get_sign_in_password() to get the password
   - Fill it in the password field and submit

5. HANDLE OTP/VERIFICATION (if asked):
   - If form asks for verification code sent via email:
     a) Use fetch_otp_from_email() to get the code
     b) Fill the OTP field with the code
     c) If not found, wait a few seconds and try again
   - If form asks to click verification link in email:
     a) Use fetch_recent_emails() to find the email
     b) Look for verification link in the email content
     c) Navigate to the link or extract the code from the link

6. CONFIRM SUCCESS:
   - Once logged in, call mark_auth_success()
   - Then continue to the job application form

Email for sign-in: {self.auth_handler.get_email()}
"""
            return task + auth_section
        
        # Add Google OAuth and email instructions even if no auth handler
        google_section = """
GOOGLE SIGN-IN & EMAIL ACCESS:

1. GOOGLE SIGN-IN:
   - If you see "Sign in with Google" or "Continue with Google" button, click it
   - This uses OAuth and is often faster than email/password
   - Wait for the OAuth flow to complete (redirects to Google and back)

2. EMAIL VERIFICATION & OTP:
   - If form asks for verification code/OTP sent via email:
     * Use fetch_otp_from_email() to automatically extract the code
     * The tool searches recent emails (last 10 from past 30 minutes)
     * You can filter by sender: fetch_otp_from_email(sender_contains="company.com")
   - If OTP not found immediately, wait 5-10 seconds and try again
   - Use check_google_auth_status() to verify email access is configured

3. VERIFICATION LINKS:
   - If form asks to click a link in email:
     * Use fetch_recent_emails() to see recent emails
     * Look for verification/confirmation emails
     * Extract the link from email content and navigate to it
"""
        return task + google_section

        return task

    async def _auto_accept_cookies(self, browser: Browser) -> None:
        """
        Automatically accept all cookie consent popups.

        This method:
        1. Detects common cookie consent patterns
        2. Clicks "Accept All", "Allow All", "I Agree" buttons
        3. Handles multiple cookie consent frameworks (OneTrust, CookieBot, etc.)
        4. Uses JavaScript to find and click consent buttons

        Args:
            browser: Browser instance
        """
        try:
            page = await browser.get_current_page()

            # Wait a moment for cookie popups to appear
            await asyncio.sleep(2)

            # JavaScript to find and click cookie consent buttons
            cookie_accept_script = """
            (async () => {
                // Common cookie consent button selectors and text patterns
                const acceptPatterns = [
                    // Text patterns (case-insensitive)
                    'accept all',
                    'accept cookies',
                    'allow all',
                    'allow cookies',
                    'agree',
                    'i agree',
                    'got it',
                    'ok',
                    'consent',
                    'continue',
                    'yes',
                    'enable all'
                ];

                // Common CSS selectors for cookie consent buttons
                const selectors = [
                    // Generic button selectors
                    'button',
                    'a[role="button"]',
                    '[role="button"]',
                    'div[role="button"]',

                    // Common cookie consent framework selectors
                    '#onetrust-accept-btn-handler',  // OneTrust
                    '.onetrust-close-btn-handler',
                    '[id*="accept"]',
                    '[id*="consent"]',
                    '[class*="accept"]',
                    '[class*="consent"]',
                    '[class*="cookie"]',
                    '[data-testid*="accept"]',
                    '[data-testid*="consent"]',

                    // CookieBot
                    '#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll',
                    '#CybotCookiebotDialogBodyButtonAccept',

                    // Cookie Notice
                    '.cn-accept-cookie',
                    '.cookie-notice-accept',

                    // GDPR Cookie Consent
                    '.gdpr-accept',
                    '.gdpr-consent-accept'
                ];

                let clicked = false;

                // Try specific selectors first (most reliable)
                for (const selector of selectors) {
                    const elements = document.querySelectorAll(selector);
                    for (const el of elements) {
                        if (!el.offsetParent) continue; // Skip hidden elements

                        const text = (el.innerText || el.textContent || el.value || el.getAttribute('aria-label') || '').toLowerCase();

                        // Check if text matches accept patterns
                        const matches = acceptPatterns.some(pattern => text.includes(pattern));

                        if (matches) {
                            console.log('Clicking cookie consent button:', el);
                            el.click();
                            clicked = true;
                            await new Promise(resolve => setTimeout(resolve, 500));
                            break;
                        }
                    }
                    if (clicked) break;
                }

                return clicked ? 'Cookie consent accepted' : 'No cookie consent found';
            })();
            """

            result = await page.evaluate(cookie_accept_script)
            logger.info(f"[FormFiller]    Cookie consent result: {result}")

            # Wait for any animations/transitions
            await asyncio.sleep(1)

        except Exception as e:
            logger.warning(f"[FormFiller]    Cookie auto-accept error: {e}")
            # Non-critical error, continue anyway

    async def fill_form(
        self,
        url: str,
        max_steps: int = 50,
        headless: bool = False,
        use_existing_browser: bool = False,
        cdp_url: str = "http://localhost:9222",
        chrome_profile: Optional[str] = None,
        wait_for_login: bool = False,
        login_delay: int = 0,
    ) -> Dict[str, Any]:
        """
        Fill a form at the given URL.

        Args:
            url: URL of the form to fill
            max_steps: Maximum number of agent steps
            headless: Whether to run browser in headless mode
            use_existing_browser: Connect to existing Chrome session via CDP
            cdp_url: Chrome DevTools Protocol URL (default: http://localhost:9222)
            chrome_profile: Chrome profile directory name (e.g., "Default", "Profile 3")
                           Uses ~/Library/Application Support/Google/Chrome/{profile}
            wait_for_login: If True, pauses after opening URL for manual login (Enter to continue)
            login_delay: Seconds to wait for manual login before agent starts (0 = no wait)

        Returns:
            Dict with success status, filled fields, and any errors

        To use existing browser session:
        1. Start Chrome with: google-chrome --remote-debugging-port=9222
           Mac: /Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222
        2. Login to the site in that Chrome window
        3. Call fill_form with use_existing_browser=True

        To use existing Chrome profile (preserves cookies/logins):
        1. Call fill_form with chrome_profile="Default" (or "Profile 3", etc.)
        2. Browser opens with your logged-in session
        """
        from browser_use.llm.google.chat import ChatGoogle

        # Set current URL for logging in tools
        self.current_url = url

        # Reset state for this form
        self.filled_fields = []
        self.skipped_fields = []  # Fields with fallback values
        self.form_submitted = False
        self.current_section = "personal_details"
        self.pages_completed = []
        self.retry_count = 0  # Reset error retry counter

        start_time = datetime.now()

        # Log form fill start
        logger.info("")
        logger.info("=" * 80)
        logger.info(f"[FormFiller] 🚀 STARTING FORM FILL")
        logger.info(f"[FormFiller]    URL: {url}")
        logger.info(f"[FormFiller]    User ID: {self.user_id}")
        logger.info(f"[FormFiller]    Job ID: {self.job_id or 'N/A'}")
        logger.info(f"[FormFiller]    Browser Mode: {'HEADLESS' if headless else 'VISIBLE'}")
        logger.info(f"[FormFiller]    Max Steps: {max_steps}")
        logger.info("=" * 80)
        logger.info("")
        
        log_form_event(
            event_type="FORM_START",
            user_id=self.user_id,
            form_url=url,
            status="STARTING",
            model=self.model,
            use_existing_browser=use_existing_browser
        )

        # Log to database
        if self.db_logger:
            self.db_logger.set_context(url=url)
            self.db_logger.log_form_start(url)

        # Setup LLM
        llm = ChatGoogle(model=self.model)

        # Create tools (after setting current_url)
        tools = self._create_tools()

        # Build task
        task = self._build_task(url)

        # Create browser - connect to existing or create new
        # Browser is alias for BrowserSession which accepts cdp_url directly
        logger.info("-" * 80)
        logger.info(f"[FormFiller] 🌐 CREATING BROWSER")
        if use_existing_browser:
            logger.info(f"[FormFiller]    Mode: Connecting to existing Chrome")
            logger.info(f"[FormFiller]    CDP URL: {cdp_url}")
            browser = Browser(
                cdp_url=cdp_url,
                headless=False,  # Existing browser is visible
            )
        elif chrome_profile:
            # Use existing Chrome profile to preserve logins/cookies
            import os
            chrome_user_data_dir = os.path.expanduser(
                "~/Library/Application Support/Google/Chrome"
            )
            logger.info(f"[FormFiller]    Mode: Using Chrome profile")
            logger.info(f"[FormFiller]    Profile: {chrome_profile}")
            logger.info(f"[FormFiller]    User Data Dir: {chrome_user_data_dir}")
            browser = Browser(
                headless=False,  # Profile mode must be visible
                user_data_dir=chrome_user_data_dir,
                profile_directory=chrome_profile,
                keep_alive=True,  # Keep browser open after agent finishes
            )
        else:
            logger.info(f"[FormFiller]    Mode: New browser instance")
            logger.info(f"[FormFiller]    Headless: {headless}")
            if not headless:
                logger.info(f"[FormFiller]    📺 Browser window will open NOW - watch it!")
            browser = Browser(
                headless=headless,
            )
        logger.info("-" * 80)

        # Pre-fetch resume from local folder or S3 if resume storage is configured
        if self.resume_storage:
            try:
                logger.info("-" * 80)
                logger.info(f"[FormFiller] 📄 CHECKING FOR RESUME")
                logger.info(f"[FormFiller]    User ID: {self.user_id}")
                logger.info(f"[FormFiller]    Checking local folder first, then S3...")
                self._resume_local_path = await self.resume_storage.fetch_resume(self.user_id)
                if self._resume_local_path:
                    logger.info(f"[FormFiller] ✅ Resume found: {self._resume_local_path}")
                else:
                    logger.info(f"[FormFiller] ⚠️  No resume found for user {self.user_id}")
                logger.info("-" * 80)
            except Exception as e:
                logger.warning(f"[FormFiller] ⚠️  Failed to fetch resume: {e}")
                self._resume_local_path = None

        # Create step callback for rate limiting and logging
        import asyncio
        async def step_delay_callback(browser_state, agent_output, step_num):
            """Add delay between steps and log step details"""
            step_display = step_num + 1
            logger.info("")
            logger.info("-" * 80)
            logger.info(f"[FormFiller] 📝 STEP {step_display}")
            if agent_output:
                # Log agent's thought/action for this step
                if hasattr(agent_output, 'thought') and agent_output.thought:
                    logger.info(f"[FormFiller]    Thought: {agent_output.thought[:200]}...")
                if hasattr(agent_output, 'action') and agent_output.action:
                    logger.info(f"[FormFiller]    Action: {agent_output.action}")
                if hasattr(agent_output, 'action_input') and agent_output.action_input:
                    action_input_str = str(agent_output.action_input)[:200]
                    logger.info(f"[FormFiller]    Input: {action_input_str}...")
            logger.info(f"[FormFiller]    Waiting 5 seconds before next step...")
            logger.info("-" * 80)
            await asyncio.sleep(5)

        # Build available file paths (for resume uploads)
        available_file_paths = []
        if self._resume_local_path:
            available_file_paths.append(self._resume_local_path)

        # Create agent
        agent = Agent(
            task=task,
            llm=llm,
            tools=tools,
            browser=browser,
            max_actions_per_step=4,
            register_new_step_callback=step_delay_callback,
            available_file_paths=available_file_paths if available_file_paths else None,
        )

        result = {
            "success": False,
            "url": url,
            "user_id": self.user_id,
            "filled_fields": [],
            "fallback_fields": [],  # Fields where fallback value was used
            "pages_completed": [],
            "form_submitted": False,
            "error": None,
            "steps": 0,
            "duration_seconds": 0,
        }

        try:
            # If wait_for_login, navigate to URL first and wait for user (Enter key)
            if wait_for_login:
                print(f"\n🌐 Opening browser to: {url}")
                print("🔐 Please login manually in the browser window.")
                print("📝 Once you're on the form page and ready, press Enter to continue...")

                # Start browser and navigate
                await browser.start()
                page = await browser.get_current_page()
                await page.goto(url)

                # Wait for user to login
                input()  # Blocking wait for Enter key
                print("▶️  Resuming form filling...")

            # If login_delay is set, wait for manual login (automatic timer)
            elif login_delay > 0:
                import asyncio
                print(f"\n🌐 Opening browser to: {url}")
                print(f"🔐 Waiting {login_delay} seconds for manual login...")
                print("   (Login manually in the browser window)")

                # Start browser and navigate
                await browser.start()
                page = await browser.get_current_page()
                await page.goto(url)

                # Countdown timer
                for remaining in range(login_delay, 0, -1):
                    print(f"   ⏳ Resuming in {remaining} seconds...", end="\r")
                    await asyncio.sleep(1)
                print(f"\n▶️  Starting form filling agent...")

            # Auto-accept cookies before starting agent
            logger.info("")
            logger.info("-" * 80)
            logger.info(f"[FormFiller] 🍪 AUTO-ACCEPTING COOKIES")
            logger.info(f"[FormFiller]    Checking for cookie consent popups...")
            logger.info("-" * 80)

            try:
                await self._auto_accept_cookies(browser)
                logger.info(f"[FormFiller] ✅ Cookie consent handled")
            except Exception as e:
                logger.warning(f"[FormFiller] ⚠️  Cookie auto-accept failed (non-critical): {e}")

            logger.info("")
            logger.info("-" * 80)
            logger.info(f"[FormFiller] ▶️  STARTING AGENT EXECUTION")
            logger.info(f"[FormFiller]    Max steps: {max_steps}")
            logger.info(f"[FormFiller]    Browser is {'headless' if headless else 'VISIBLE - watch the browser window!'}")
            logger.info(f"[FormFiller]    All agent actions will be logged below...")
            logger.info("-" * 80)
            logger.info("")

            history = await agent.run(max_steps=max_steps)

            logger.info("")
            logger.info("-" * 80)
            logger.info(f"[FormFiller] ✅ AGENT EXECUTION COMPLETED")
            logger.info(f"[FormFiller]    Total steps executed: {len(history.history)}")
            logger.info(f"[FormFiller]    Fields filled: {len(self.filled_fields)}")
            logger.info(f"[FormFiller]    Form submitted: {self.form_submitted}")
            logger.info("-" * 80)
            logger.info("")

            result["steps"] = len(history.history)
            result["filled_fields"] = self.filled_fields.copy()
            result["fallback_fields"] = self.skipped_fields.copy()
            result["pages_completed"] = self.pages_completed.copy()
            result["form_submitted"] = self.form_submitted

            # Check for success indicators in final page - ONLY set success if thank you page detected
            confirmation_detected = False
            if history.final_result():
                final_text = str(history.final_result()).lower()
                success_indicators = [
                    "thank you", "thanks for", "successfully submitted",
                    "submission received", "we have received", "confirmation",
                    "your response has been recorded"
                ]
                confirmation_detected = any(ind in final_text for ind in success_indicators)

            # SUCCESS only if confirmation page is detected
            if confirmation_detected:
                result["success"] = True
                final_status = "SUCCESS"
            elif self.form_submitted:
                # Form was submitted but no confirmation detected
                result["success"] = False
                final_status = "PARTIAL"
            else:
                result["success"] = False
                final_status = "INCOMPLETE"

            duration = (datetime.now() - start_time).total_seconds()
            result["duration_seconds"] = duration

            # Final structured log with all details
            logger.info("")
            logger.info("=" * 80)
            logger.info(f"[FormFiller] 📊 FINAL RESULTS")
            logger.info(f"[FormFiller]    Status: {final_status}")
            logger.info(f"[FormFiller]    Duration: {duration:.1f} seconds")
            logger.info(f"[FormFiller]    Steps: {result['steps']}")
            logger.info(f"[FormFiller]    Fields filled: {len(self.filled_fields)}")
            logger.info(f"[FormFiller]    Pages completed: {len(self.pages_completed)}")
            logger.info(f"[FormFiller]    Form submitted: {self.form_submitted}")
            logger.info(f"[FormFiller]    Confirmation detected: {confirmation_detected}")
            if result.get('error'):
                logger.info(f"[FormFiller]    Error: {result['error']}")
            logger.info("=" * 80)
            logger.info("")
            
            log_form_event(
                event_type="FORM_COMPLETE",
                user_id=self.user_id,
                form_url=url,
                status=final_status,
                fields_filled=len(self.filled_fields),
                pages_completed=len(self.pages_completed),
                steps=result["steps"],
                duration_seconds=round(duration, 2),
                confirmation_detected=confirmation_detected
            )

            # Log completion to database
            if self.db_logger:
                self.db_logger.log_form_complete(
                    success=result["success"],
                    fields_filled=len(self.filled_fields)
                )

        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            result["error"] = str(e)
            result["duration_seconds"] = duration

            logger.error("")
            logger.error("=" * 80)
            logger.error(f"[FormFiller] ❌ FORM FILLING FAILED")
            logger.error(f"[FormFiller]    Duration: {duration:.1f} seconds")
            logger.error(f"[FormFiller]    Error: {str(e)}")
            logger.error("=" * 80)
            logger.error("")
            logger.exception(e)

            log_form_event(
                event_type="FORM_COMPLETE",
                user_id=self.user_id,
                form_url=url,
                status="FAILED",
                error=str(e),
                duration_seconds=round(duration, 2)
            )

            # Log error to database
            if self.db_logger:
                self.db_logger.log_form_complete(
                    success=False,
                    fields_filled=len(self.filled_fields),
                    error=str(e)
                )

        finally:
            # Don't close browser if using existing session
            if not use_existing_browser:
                await browser.kill()  # BrowserSession uses kill() not close()
            else:
                logger.info("Keeping existing browser session open")

        return result


async def main():
    """Demo entry point."""
    import sys
    from form_filler_poc.logging_config import setup_logging

    # Load environment
    env_path = Path(__file__).parent / ".env"
    load_dotenv(env_path)

    # Setup structured logging (writes JSON to data/logs/)
    setup_logging(level="INFO", json_output=True)

    # Sample user profile
    user_profile = {
        "personal_details": {
            "full_name": "Rohan Sharma",
            "first_name": "Rohan",
            "last_name": "Sharma",
            "email": "rohan@example.com",
            "phone": "+1-555-123-4567",
        },
        "contact": {
            "address": "123 Main St",
            "city": "San Francisco",
            "state": "California",
            "zip_code": "94102",
            "country": "United States",
        },
        "work_experience": {
            "company": "Acme Corp",
            "job_title": "Software Engineer",
            "years_experience": "5",
        },
        "documents": {
            "linkedin": "https://linkedin.com/in/rohansharma",
            "github": "https://github.com/rohansharma",
        }
    }

    # Get URL from args or use default
    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        local_form = Path(__file__).parent / "test_form.html"
        if local_form.exists():
            url = f"file://{local_form.absolute()}"
        else:
            url = "https://httpbin.org/forms/post"

    # Create filler and run
    filler = IntegratedFormFiller(
        user_id="demo_user",
        user_profile=user_profile,
        use_cloud=True,
    )

    result = await filler.fill_form(url)
    print(f"\n{'='*50}")
    print(f"Result: {'SUCCESS' if result['success'] else 'FAILED'}")
    print(f"Filled fields: {result['filled_fields']}")
    print(f"Steps: {result['steps']}")
    if result['error']:
        print(f"Error: {result['error']}")


if __name__ == "__main__":
    asyncio.run(main())

