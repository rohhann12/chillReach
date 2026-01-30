"""
Auto-apply tool for automated job application form filling.

Integrates with IntegratedFormFiller to fill job application forms using browser automation.
Opens browser in visible mode (non-headless) for monitoring and debugging.
"""

import logging
from typing import Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


async def run_auto_apply_tool(
    user_id: str,
    job_id: str,
    apply_url: str,
    user_profile: Dict[str, Any],
    job_details: Dict[str, Any],
    headless: bool = False,  # Default to False for visibility
    max_steps: int = 100
) -> Dict[str, Any]:
    """
    Run the auto-apply tool to fill a job application form.
    
    Uses IntegratedFormFiller with browser-use agent to:
    1. Open browser to apply_url (in visible mode)
    2. Navigate through form pages
    3. Fill fields using user profile data from ChromaDB
    4. Handle OTP/verification if needed
    5. Submit the form
    
    Args:
        user_id: The user's ID
        job_id: The job ID being applied to (used for database logging)
        apply_url: The URL of the job application form
        user_profile: User's profile data from ChromaDB
        job_details: Job details from the database
        headless: Whether to run browser in headless mode (default: False for visibility)
        max_steps: Maximum number of agent steps (default: 100)
        
    Returns:
        Dict with status, success, filled_fields, steps, and any errors
    """
    company_name = job_details.get('companyName', 'Unknown Company')
    job_title = job_details.get('title', 'Unknown Position')
    
    start_time = datetime.utcnow()
    
    logger.info("=" * 80)
    logger.info(f"[AutoApply] 🤖 AUTO-APPLY TOOL CALLED")
    logger.info(f"[AutoApply]    User ID: {user_id}")
    logger.info(f"[AutoApply]    Job ID: {job_id}")
    logger.info(f"[AutoApply]    Company: {company_name}")
    logger.info(f"[AutoApply]    Position: {job_title}")
    logger.info(f"[AutoApply]    Apply URL: {apply_url}")
    logger.info(f"[AutoApply]    Browser Mode: {'HEADLESS' if headless else 'VISIBLE (you can watch!)'}")
    logger.info(f"[AutoApply]    Max Steps: {max_steps}")
    logger.info("=" * 80)
    
    # Log user profile sections
    logger.info("-" * 80)
    logger.info(f"[AutoApply] 📋 USER PROFILE DATA FROM CHROMADB:")
    total_fields = 0
    for section_name, section_data in user_profile.items():
        if isinstance(section_data, dict):
            field_count = len(section_data)
            total_fields += field_count
            logger.info(f"[AutoApply]    ✓ {section_name}: {field_count} fields")
            # Log a few sample fields for visibility
            sample_fields = list(section_data.items())[:3]
            for field_key, field_value in sample_fields:
                value_preview = str(field_value)[:50] + "..." if len(str(field_value)) > 50 else str(field_value)
                logger.info(f"[AutoApply]       - {field_key}: {value_preview}")
        elif isinstance(section_data, list):
            logger.info(f"[AutoApply]    ✓ {section_name}: {len(section_data)} items")
        else:
            logger.info(f"[AutoApply]    ✓ {section_name}: {type(section_data).__name__}")
    logger.info(f"[AutoApply]    Total profile fields: {total_fields}")
    logger.info("-" * 80)
    
    # Log job details
    logger.info("-" * 80)
    logger.info(f"[AutoApply] 📋 JOB DETAILS:")
    logger.info(f"[AutoApply]    - Title: {job_title}")
    logger.info(f"[AutoApply]    - Company: {company_name}")
    logger.info(f"[AutoApply]    - Location: {job_details.get('location', 'N/A')}")
    logger.info(f"[AutoApply]    - Employment Type: {job_details.get('employmentType', 'N/A')}")
    logger.info(f"[AutoApply]    - Apply URL: {apply_url}")
    logger.info("-" * 80)
    
    try:
        # Step 1: Initialize IntegratedFormFiller
        logger.info("-" * 80)
        logger.info(f"[AutoApply] 🔧 STEP 1: INITIALIZING FORM FILLER")
        logger.info(f"[AutoApply]    Creating IntegratedFormFiller instance...")
        logger.info(f"[AutoApply]    - User ID: {user_id}")
        logger.info(f"[AutoApply]    - Job ID: {job_id} (for database logging)")
        logger.info(f"[AutoApply]    - Resume storage: Enabled")
        logger.info(f"[AutoApply]    - Email reader: Enabled (if Google OAuth connected)")
        
        from form_filler_poc.services.integrated_form_filler import IntegratedFormFiller
        
        filler = IntegratedFormFiller(
            user_id=user_id,
            user_profile=user_profile,
            use_cloud=True,
            model="gemini-2.0-flash",
            enable_resume_storage=True,
            job_id=job_id  # Enable database logging
        )
        
        logger.info(f"[AutoApply] ✅ Form filler initialized successfully")
        logger.info("-" * 80)
        
        # Step 2: Open browser and start form filling
        logger.info("-" * 80)
        logger.info(f"[AutoApply] 🌐 STEP 2: OPENING BROWSER")
        logger.info(f"[AutoApply]    URL: {apply_url}")
        logger.info(f"[AutoApply]    Mode: {'Headless (background)' if headless else 'VISIBLE - Browser window will open now!'}")
        logger.info(f"[AutoApply]    Action: Starting browser automation...")
        logger.info("-" * 80)
        
        if not headless:
            logger.info("")
            logger.info("🔍 MONITORING MODE: Browser window is opening in VISIBLE mode")
            logger.info("   You can watch the agent fill the form in real-time!")
            logger.info("   All actions will be logged below as they happen.")
            logger.info("")
        
        # Run form filling
        result = await filler.fill_form(
            url=apply_url,
            max_steps=max_steps,
            headless=headless  # False = visible browser for monitoring
        )
        
        # Step 3: Log results
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        logger.info("-" * 80)
        logger.info(f"[AutoApply] ✅ STEP 3: FORM FILLING COMPLETED")
        logger.info(f"[AutoApply]    Duration: {duration:.1f} seconds")
        logger.info(f"[AutoApply]    Steps executed: {result.get('steps', 0)}")
        logger.info(f"[AutoApply]    Fields filled: {len(result.get('filled_fields', []))}")
        logger.info(f"[AutoApply]    Form submitted: {result.get('form_submitted', False)}")
        logger.info(f"[AutoApply]    Success: {result.get('success', False)}")
        
        if result.get('filled_fields'):
            logger.info(f"[AutoApply]    Filled fields: {', '.join(result.get('filled_fields', [])[:10])}")
            if len(result.get('filled_fields', [])) > 10:
                logger.info(f"[AutoApply]    ... and {len(result.get('filled_fields', [])) - 10} more")
        
        if result.get('fallback_fields'):
            logger.info(f"[AutoApply]    Fallback fields (used LLM): {len(result.get('fallback_fields', []))}")
        
        if result.get('pages_completed'):
            logger.info(f"[AutoApply]    Pages completed: {len(result.get('pages_completed', []))}")
            for page in result.get('pages_completed', []):
                logger.info(f"[AutoApply]       - Page {page.get('page', '?')} ({page.get('section', 'unknown')}): {page.get('fields', 0)} fields")
        
        if result.get('error'):
            logger.warning(f"[AutoApply]    ⚠️  Error: {result.get('error')}")
        
        logger.info("-" * 80)
        logger.info("=" * 80)
        
        return {
            "status": "success" if result.get("success") else "partial" if result.get("form_submitted") else "failed",
            "success": result.get("success", False),
            "form_submitted": result.get("form_submitted", False),
            "apply_url": apply_url,
            "filled_fields": result.get("filled_fields", []),
            "fallback_fields": result.get("fallback_fields", []),
            "pages_completed": result.get("pages_completed", []),
            "steps": result.get("steps", 0),
            "duration_seconds": duration,
            "error": result.get("error"),
            "confirmation_detected": result.get("success", False)
        }
        
    except Exception as e:
        duration = (datetime.utcnow() - start_time).total_seconds()
        error_msg = str(e)
        
        logger.error("=" * 80)
        logger.error(f"[AutoApply] ❌ FORM FILLING FAILED")
        logger.error(f"[AutoApply]    Duration: {duration:.1f} seconds")
        logger.error(f"[AutoApply]    Error: {error_msg}")
        logger.error("=" * 80)
        logger.exception(e)
        
        return {
            "status": "failed",
            "success": False,
            "form_submitted": False,
            "apply_url": apply_url,
            "filled_fields": [],
            "steps": 0,
            "duration_seconds": duration,
            "error": error_msg
        }

