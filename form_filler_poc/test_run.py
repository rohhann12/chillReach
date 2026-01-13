"""
Test script to run the form filler on a real form.

This demonstrates:
1. Per-user vector memory (ChromaDB)
2. browser-use for browser automation
3. Gemini LLM for reasoning
"""

import asyncio
import logging
import os
from pathlib import Path
from dotenv import load_dotenv
from browser_use.agent.service import Agent
from browser_use.browser.profile import BrowserProfile
from browser_use.llm.google.chat import ChatGoogle

# Import our custom components
from form_filler_poc.user_memory import UserMemoryStore

# Load environment variables from form_filler_poc/.env
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

# Configure logging
log_level = os.getenv("LOG_LEVEL", "INFO")
logging.basicConfig(
    level=getattr(logging, log_level),
    format="%(levelname)-8s [%(name)s] %(message)s"
)
logger = logging.getLogger(__name__)


async def main():
    """Run the form filler test with per-user vector memory."""

    # =========================================================================
    # Step 1: Initialize per-user vector memory
    # =========================================================================
    persist_dir = os.getenv("CHROMA_PERSIST_DIR") or None
    memory_store = UserMemoryStore(persist_directory=persist_dir)

    # =========================================================================
    # Step 2: Add user profile to vector DB
    # =========================================================================
    user_id = "rohan_sharma_001"
    user_data = {
        "full_name": "Rohan Sharma",
        "first_name": "Rohan",
        "last_name": "Sharma",
        "email": "r@r.com",
        "email_address": "r@r.com",
        "title": "Mr.",
        "phone": "+1-555-123-4567",
        "phone_number": "+1-555-123-4567",
        "address": "123 Main St, San Francisco, CA 94102",
        "city": "San Francisco",
        "state": "California",
        "country": "USA",
        "zip_code": "94102",
    }

    # Store user data in vector DB (semantic search enabled)
    memory_store.add_user_profile(user_id, user_data)
    logger.info(f"✅ Added user profile to vector DB: {user_id}")

    # Test semantic search
    test_queries = ["email address", "phone number", "full name"]
    for query in test_queries:
        results = memory_store.query_user_data(user_id, query, n_results=1)
        if results:
            logger.info(f"   Query '{query}' → {results[0]['field_name']}: {results[0]['value']}")

    # =========================================================================
    # Step 3: Set up browser-use with Gemini
    # =========================================================================
    url = "https://sites.google.com/maluktimor.org/job-application-form/home"

    logger.info(f"\n🌐 Starting form fill for: {url}")

    # Create the task instruction with user data context
    task = f"""
    Go to {url} and fill out the job application form.

    Use this information to fill the form:
    - Name: {user_data['full_name']}
    - Email: {user_data['email']}
    - Phone: {user_data['phone']}
    - I am {user_data['title']} {user_data['first_name']} {user_data['last_name']}

    Look for form fields and fill them with the provided information.
    After filling, submit the form if there's a submit button.
    """

    # Browser profile
    headless = os.getenv("BROWSER_HEADLESS", "false").lower() == "true"
    browser_profile = BrowserProfile(headless=headless)

    # Initialize LLM - try Gemini, fallback to OpenAI
    try:
        model = os.getenv("DEFAULT_MODEL", "gemini-2.0-flash")
        llm = ChatGoogle(model=model)
        logger.info(f"Using Google model: {model}")
    except Exception as e:
        logger.warning(f"Gemini failed: {e}, falling back to OpenAI")
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(model="gpt-4o-mini")
        logger.info("Using OpenAI gpt-4o-mini")

    # Initialize browser-use agent
    agent = Agent(
        task=task,
        llm=llm,
        browser_profile=browser_profile,
    )

    # =========================================================================
    # Step 4: Run the agent
    # =========================================================================
    try:
        max_steps = int(os.getenv("MAX_WORKFLOW_STEPS", "30"))
        logger.info(f"🚀 Running agent (max {max_steps} steps)...")
        result = await agent.run(max_steps=max_steps)
        logger.info(f"📋 Result: {result}")
        logger.info("✅ Form fill completed!")
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())

