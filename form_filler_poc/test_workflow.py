"""
Test the FormFillerWorkflow with llama-index steps.

This demonstrates the architecture without actual LLM/DB calls:
1. Mock UserMemoryStore
2. Mock agents
3. llama-index Workflow - event-driven orchestration
"""

import asyncio
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)-8s [%(name)s] %(message)s"
)
logger = logging.getLogger(__name__)


def create_mock_llm():
    """Create a mock LLM for testing without API calls."""
    from unittest.mock import AsyncMock, MagicMock
    from langchain_core.messages import AIMessage
    
    mock_llm = MagicMock()
    
    # Manager response
    manager_response = AIMessage(content="""
<plan>
1. Navigate to the form page
2. Fill in the name field
3. Fill in the email field
4. Submit the form
</plan>
<next_subgoal>Fill in the email field</next_subgoal>
<reasoning>Need to fill the email field with user's email</reasoning>
""")
    
    # Executor response
    executor_response = AIMessage(content="""
<action>type</action>
<selector>input[name="email"]</selector>
<value></value>
<reasoning>Need to type email into the email input field</reasoning>
""")
    
    # Filler response
    filler_response = AIMessage(content="""
<value>r@r.com</value>
<confidence>high</confidence>
<reasoning>Found exact match for email in user data</reasoning>
""")
    
    # Rotate responses
    responses = [manager_response, executor_response, filler_response]
    call_count = [0]
    
    async def mock_ainvoke(messages):
        response = responses[call_count[0] % len(responses)]
        call_count[0] += 1
        return response
    
    mock_llm.ainvoke = mock_ainvoke
    return mock_llm


async def main():
    """Test the FormFillerWorkflow with mocks."""
    from unittest.mock import MagicMock
    from llama_index.core.workflow import StartEvent

    logger.info("🔧 Creating mock memory store...")

    # Create mock memory store
    memory_store = MagicMock()
    memory_store.get_all_user_data.return_value = {
        "full_name": "Rohan Sharma",
        "email": "r@r.com",
        "phone": "+1-555-123-4567",
    }
    memory_store.query_user_data.return_value = [
        {"field_name": "email", "value": "r@r.com", "confidence": 0.95}
    ]

    user_id = "rohan_sharma_001"

    # Use mock LLM
    llm = create_mock_llm()

    # Import workflow
    from form_filler_poc.workflow import FormFillerWorkflow

    logger.info("🔧 Creating FormFillerWorkflow...")
    workflow = FormFillerWorkflow(
        llm=llm,
        memory_store=memory_store,
        user_id=user_id,
        max_steps=5,
    )

    logger.info("🚀 Running workflow...")

    result = await workflow.run(
        start_event=StartEvent(
            url="https://example.com/form",
            instruction="Fill out the job application form"
        )
    )

    logger.info(f"\n📋 Result: {result}")
    logger.info("✅ Workflow test completed!")


if __name__ == "__main__":
    asyncio.run(main())

