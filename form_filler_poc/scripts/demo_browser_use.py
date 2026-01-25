"""
Demo: browser-use + per-user vector memory form filler.

This demonstrates the integration between:
1. browser-use Agent for browser automation
2. UserMemoryStore for per-user vector database
3. Custom tools for memory-augmented form filling

The agent will:
1. Navigate to a form
2. Detect form fields
3. Use semantic search to match fields to user data
4. Fill the form and submit
"""

import asyncio
import logging
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)-8s [%(name)s] %(message)s"
)
logger = logging.getLogger(__name__)


def setup_user_memory():
    """Set up the user memory store with profile data."""
    from form_filler_poc.services.user_memory import UserMemoryStore

    persist_dir = os.getenv("CHROMA_PERSIST_DIR") or None
    memory_store = UserMemoryStore(persist_directory=persist_dir)

    user_id = "demo_user"
    user_data = {
        "full_name": "Rohan Sharma",
        "first_name": "Rohan",
        "last_name": "Sharma",
        "email": "rohan@example.com",
        "phone": "+1-555-123-4567",
        "address": "123 Main St, San Francisco, CA 94102",
        "city": "San Francisco",
        "state": "California",
        "zip_code": "94102",
        "country": "United States",
        "company": "Acme Corp",
        "job_title": "Software Engineer",
        "linkedin": "https://linkedin.com/in/rohansharma",
        "github": "https://github.com/rohansharma",
    }

    memory_store.add_user_profile(user_id, user_data)
    logger.info(f"✅ Loaded user profile: {user_id}")

    return memory_store, user_id


async def run_form_filler(url: str):
    """Run the form filler on a given URL."""
    from browser_use import Agent, Browser
    from form_filler_poc.services.browser_tools import create_form_filler_tools, build_form_fill_task

    # Setup memory
    memory_store, user_id = setup_user_memory()

    # Create custom tools
    tools = create_form_filler_tools(memory_store, user_id)

    # Build the task with user data context
    task = build_form_fill_task(url, memory_store, user_id)
    logger.info(f"📋 Task:\n{task[:200]}...")

    # Setup LLM using browser-use's native wrapper
    from browser_use.llm.google.chat import ChatGoogle
    model = os.getenv("DEFAULT_MODEL", "gemini-2.0-flash")
    llm = ChatGoogle(model=model)
    logger.info(f"Using browser-use ChatGoogle with model: {model}")

    # Create and run agent
    agent = Agent(
        task=task,
        llm=llm,
    )

    logger.info(f"\n🚀 Starting form fill for: {url}")

    try:
        history = await agent.run()
        logger.info(f"\n✅ Completed! Steps: {len(history.history)}")
        return history
    except Exception as e:
        logger.error(f"❌ Failed: {e}")
        raise


async def main():
    """Main entry point."""
    import sys

    # Default to local test form or httpbin
    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        # Use our local test form
        local_form = Path(__file__).parent / "test_form.html"
        if local_form.exists():
            url = f"file://{local_form.absolute()}"
        else:
            url = "https://httpbin.org/forms/post"

    await run_form_filler(url)


if __name__ == "__main__":
    asyncio.run(main())

