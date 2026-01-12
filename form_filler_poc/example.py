"""
Example usage of the Form Filler POC.

This demonstrates how to use the multi-agent form filling system
to automatically fill out a web form using stored user data.
"""

import asyncio
import logging
from dotenv import load_dotenv

from form_filler_poc.workflow import FormFillerWorkflow

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def main():
    """Run the form filler example."""
    # Load environment variables (for OPENAI_API_KEY)
    load_dotenv()
    
    # Example user data - this would typically come from a database or user input
    user_data = {
        "first_name": "John",
        "last_name": "Doe",
        "email": "john.doe@example.com",
        "phone": "+1-555-123-4567",
        "address": "123 Main Street",
        "city": "San Francisco",
        "state": "California",
        "zip_code": "94102",
        "country": "United States",
        "company": "Acme Corp",
        "job_title": "Software Engineer",
        "linkedin": "https://linkedin.com/in/johndoe",
        "github": "https://github.com/johndoe",
        "years_experience": "5",
        "education": "Bachelor's in Computer Science",
        "university": "Stanford University",
    }
    
    # Create the workflow
    workflow = FormFillerWorkflow(
        user_data=user_data,
        model_name="gpt-4o-mini",  # Use a capable model
        headless=False,  # Set to True for headless mode
        max_steps=30,
    )
    
    # Example: Fill out a job application form
    # Replace with an actual form URL for testing
    form_url = "https://example.com/job-application"
    
    logger.info(f"Starting form fill for: {form_url}")
    
    result = await workflow.run(
        url=form_url,
        instruction="Fill out the job application form with my information"
    )
    
    logger.info(f"Result: {result}")
    
    if result["success"]:
        logger.info(f"✅ Form filled successfully!")
        logger.info(f"   Actions taken: {result['actions_taken']}")
        logger.info(f"   Steps: {result['steps']}")
    else:
        logger.error(f"❌ Form filling failed: {result['summary']}")


async def demo_memory_search():
    """Demonstrate the memory search functionality."""
    from form_filler_poc.memory import MemoryStore
    
    # Create memory store with user data
    memory = MemoryStore()
    memory.add_user_data({
        "first_name": "John",
        "last_name": "Doe",
        "email": "john.doe@example.com",
        "phone_number": "+1-555-123-4567",
        "street_address": "123 Main Street",
        "city": "San Francisco",
    })
    
    # Test semantic search
    test_queries = [
        "email address",
        "phone",
        "name",
        "location",
        "contact information",
    ]
    
    print("\n=== Memory Search Demo ===\n")
    for query in test_queries:
        matches = memory.query(query, n_results=2)
        print(f"Query: '{query}'")
        for match in matches:
            print(f"  → {match['field_name']}: {match['value']}")
        print()


async def demo_agents():
    """Demonstrate individual agent functionality."""
    from form_filler_poc.state import FormFillerState
    from form_filler_poc.memory import MemoryStore
    from form_filler_poc.agents.manager_agent import ManagerAgent
    from form_filler_poc.agents.executor_agent import ExecutorAgent
    from form_filler_poc.agents.filler_agent import FillerAgent
    
    print("\n=== Agent Demo ===\n")
    
    # Setup
    memory = MemoryStore()
    memory.add_user_data({
        "first_name": "John",
        "email": "john@example.com",
    })
    
    state = FormFillerState(
        instruction="Fill out the contact form",
        target_url="https://example.com/contact",
        page_content="<form><input name='name' placeholder='Your name'><input name='email' type='email'></form>",
        form_fields=[
            {"name": "name", "type": "text", "label": "Your name"},
            {"name": "email", "type": "email", "label": "Email address"},
        ]
    )
    
    # Test Manager
    print("1. ManagerAgent planning...")
    manager = ManagerAgent()
    plan = await manager.plan(state, ["first_name", "email"])
    print(f"   Plan: {plan.get('plan', 'No plan')[:100]}...")
    print(f"   Next subgoal: {plan.get('next_subgoal', 'None')}")
    
    # Test Filler
    print("\n2. FillerAgent finding value...")
    filler = FillerAgent(memory_store=memory)
    field_value = await filler.get_field_value({"label": "email address", "type": "email"})
    print(f"   Value: {field_value.get('value', 'None')}")
    print(f"   Confidence: {field_value.get('confidence', 'unknown')}")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "memory":
            asyncio.run(demo_memory_search())
        elif sys.argv[1] == "agents":
            asyncio.run(demo_agents())
        else:
            asyncio.run(main())
    else:
        asyncio.run(main())

