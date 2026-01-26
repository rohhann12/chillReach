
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
        """
        self.user_id = user_id
        self.model = model
        self.current_url = ""  # Will be set when fill_form is called

        # Initialize memory store
        from .user_memory import UserMemoryStore
        self.memory_store = UserMemoryStore(use_cloud=use_cloud)

        # Initialize LLM decision layer for fallback logic
        self.decision_layer = LLMDecisionLayer(model=model)

        # Initialize resume storage (S3)
        self.resume_storage = None
        self._resume_local_path: Optional[str] = None
        if enable_resume_storage:
            try:
                from .resume_storage import ResumeStorageService
                import os
                if os.getenv("RESUME_S3_BUCKET"):
                    self.resume_storage = ResumeStorageService()
                    logger.info("Resume storage (S3) initialized")
                else:
                    logger.info("Resume storage disabled - RESUME_S3_BUCKET not set")
            except ImportError as e:
                logger.warning(f"Resume storage not available: {e}")

        # Initialize auth handler if credentials provided
        self.auth_handler: Optional[AuthHandler] = None
        if auth_email:
            credentials = AuthCredentials(email=auth_email, password=auth_password)
            self.auth_handler = AuthHandler(credentials)
            logger.info(f"Auth handler initialized for {auth_email}")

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
                    filler.filled_fields.append(field_label)

                    logger.info(f"[ToolCall] ✅ ChromaDB MATCH FOUND")
                    logger.info(f"[ToolCall]    Matched field: {field_name}")
                    logger.info(f"[ToolCall]    Value: '{value[:50]}...' " if len(str(value)) > 50 else f"[ToolCall]    Value: '{value}'")
                    logger.info(f"[ToolCall]    Confidence: {results[0].get('confidence')}")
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
                        confidence=results[0].get('confidence')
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
            description="Mark form as submitted. Call this after clicking submit button."
        )
        async def mark_form_submitted(
            browser_session: BrowserSession = None
        ) -> ActionResult:
            """Mark that the form has been submitted."""
            filler.form_submitted = True
            log_form_event(
                event_type="FORM_SUBMIT",
                user_id=user_id,
                form_url=filler.current_url,
                status="SUBMITTED",
                fields_filled=len(filler.filled_fields)
            )
            return ActionResult(extracted_content="Form submission recorded")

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

                if decision.value:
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
            Fetch the user's resume from S3 storage.

            Call this tool when you encounter a resume upload field.
            It will download the resume and return the local file path
            that you can use with the upload_file action.

            Returns:
                Local file path to the resume, or error if not found
            """
            try:
                if filler.resume_storage is None:
                    return ActionResult(
                        extracted_content="RESUME_NOT_CONFIGURED: Resume storage is not configured. Skip the resume upload field."
                    )

                local_path = await filler.resume_storage.fetch_resume(user_id)

                if local_path:
                    # Store in filler for available_file_paths
                    filler._resume_local_path = local_path
                    log_form_event(
                        event_type="RESUME_FETCH",
                        user_id=user_id,
                        form_url=filler.current_url,
                        status="SUCCESS",
                        field_value=local_path
                    )
                    return ActionResult(
                        extracted_content=f"RESUME_READY: {local_path}\n\nUse this file path with the upload_file action to upload the resume."
                    )
                else:
                    return ActionResult(
                        extracted_content="RESUME_NOT_FOUND: No resume found for this user in storage. Skip the resume upload field and continue with other fields."
                    )
            except Exception as e:
                log_form_event(
                    event_type="RESUME_FETCH",
                    user_id=user_id,
                    form_url=filler.current_url,
                    status="FAILED",
                    error=str(e)
                )
                return ActionResult(
                    extracted_content=f"RESUME_ERROR: Failed to fetch resume - {str(e)}. Skip the resume upload field."
                )

        # Add auth tools if auth handler is configured
        if self.auth_handler:
            auth_tools = create_auth_tools(self.auth_handler)
            # Merge auth tools into main tools
            for name, action in auth_tools.registry.actions.items():
                tools.registry.actions[name] = action
            logger.info("Auth tools added: get_sign_in_email, get_sign_in_password, etc.")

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
   i) Use mark_page_complete() after filling all fields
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

7. ON ERRORS:
   - Use recover_from_error() to decide next action
   - Options: RETRY, SKIP, ALTERNATIVE, or ESCALATE
   - Don't give up - always try to continue

8. On the FINAL page:
   - Fill any remaining fields
   - Look for "Submit", "Complete", or "Finish" button
   - Click to submit
   - Call mark_form_submitted()

9. WAIT for confirmation page with "thank you", "success", "submitted" message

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

2. ENTER EMAIL:
   - Call get_sign_in_email() to get the email address
   - Fill it in the email/username field
   - Click "Next", "Continue", or "Sign In"

3. HANDLE PASSWORD (if asked):
   - Call get_sign_in_password() to get the password
   - Fill it in the password field and submit

4. CONFIRM SUCCESS:
   - Once logged in, call mark_auth_success()
   - Then continue to the job application form

Email for sign-in: {self.auth_handler.get_email()}
"""
            return task + auth_section

        return task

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
        log_form_event(
            event_type="FORM_START",
            user_id=self.user_id,
            form_url=url,
            status="STARTING",
            model=self.model,
            use_existing_browser=use_existing_browser
        )

        # Setup LLM
        llm = ChatGoogle(model=self.model)

        # Create tools (after setting current_url)
        tools = self._create_tools()

        # Build task
        task = self._build_task(url)

        # Create browser - connect to existing or create new
        # Browser is alias for BrowserSession which accepts cdp_url directly
        if use_existing_browser:
            logger.info(f"Connecting to existing Chrome at {cdp_url}")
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
            logger.info(f"Using Chrome profile: {chrome_profile}")
            logger.info(f"Chrome user data dir: {chrome_user_data_dir}")
            browser = Browser(
                headless=False,  # Profile mode must be visible
                user_data_dir=chrome_user_data_dir,
                profile_directory=chrome_profile,
                keep_alive=True,  # Keep browser open after agent finishes
            )
        else:
            browser = Browser(
                headless=headless,
            )

        # Pre-fetch resume from S3 if resume storage is configured
        if self.resume_storage:
            try:
                logger.info("Pre-fetching resume from S3...")
                self._resume_local_path = await self.resume_storage.fetch_resume(self.user_id)
                if self._resume_local_path:
                    logger.info(f"Resume fetched to: {self._resume_local_path}")
                else:
                    logger.info("No resume found in S3 for this user")
            except Exception as e:
                logger.warning(f"Failed to pre-fetch resume: {e}")
                self._resume_local_path = None

        # Create step callback for rate limiting (5 second delay between steps)
        import asyncio
        async def step_delay_callback(browser_state, agent_output, step_num):
            """Add delay between steps to prevent 429 rate limiting"""
            logger.info(f"[Rate Limit] Waiting 5 seconds before next step (step {step_num + 1})...")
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

            history = await agent.run(max_steps=max_steps)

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

        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            result["error"] = str(e)
            result["duration_seconds"] = duration

            log_form_event(
                event_type="FORM_COMPLETE",
                user_id=self.user_id,
                form_url=url,
                status="FAILED",
                error=str(e),
                duration_seconds=round(duration, 2)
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

