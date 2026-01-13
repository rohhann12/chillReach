"""
Test the FormFillerWorkflow with llama-index Workflow pattern.

This demonstrates the architecture without actual LLM/DB calls:
1. Mock UserMemoryStore
2. Mock LLM (llama-index compatible)
3. llama-index Workflow - event-driven orchestration
"""

import asyncio
import logging
from unittest.mock import MagicMock

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)-8s [%(name)s] %(message)s"
)
logger = logging.getLogger(__name__)


def create_mock_llm():
    """Create a mock LLM for testing (llama-index compatible)."""
    mock_llm = MagicMock()

    # Track call count to rotate responses
    call_count = [0]

    # Response patterns
    responses = [
        # Manager response
        """<plan>
1. Navigate to the form page
2. Fill in the name field
3. Fill in the email field
4. Submit the form
</plan>
<next_subgoal>Fill in the email field</next_subgoal>
<reasoning>Need to fill the email field with user's email</reasoning>""",

        # Executor response
        """<action>type</action>
<selector>input[name="email"]</selector>
<value></value>
<reasoning>Need to type email into the email input field</reasoning>""",

        # Filler response
        """<value>r@r.com</value>
<confidence>high</confidence>
<reasoning>Found exact match for email in user data</reasoning>""",

        # Manager complete response (after a few iterations)
        """<complete>true</complete>
<summary>Successfully filled all form fields</summary>""",
    ]

    async def mock_achat(messages):
        response = MagicMock()
        response.message = MagicMock()
        # Cycle through responses, use complete after 3 cycles
        idx = call_count[0] % len(responses)
        if call_count[0] >= 9:  # After 3 full cycles, return complete
            response.message.content = responses[3]
        else:
            response.message.content = responses[idx % 3]
        call_count[0] += 1
        return response

    mock_llm.achat = mock_achat
    return mock_llm


async def main():
    """Test the FormFillerWorkflow with mocks."""
    logger.info("🔧 Creating mock memory store...")

    # Create mock memory store
    memory_store = MagicMock()
    memory_store.query.return_value = [
        ("email: r@r.com", {"key": "email", "value": "r@r.com"}),
        ("full_name: Rohan Sharma", {"key": "full_name", "value": "Rohan Sharma"}),
        ("phone: +1-555-123-4567", {"key": "phone", "value": "+1-555-123-4567"}),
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
        timeout=60.0,
    )

    logger.info("🚀 Running workflow...")

    result = await workflow.run(
        url="https://example.com/form",
        instruction="Fill out the job application form"
    )

    logger.info(f"\n📋 Result: {result}")
    logger.info("✅ Workflow test completed!")


if __name__ == "__main__":
    asyncio.run(main())

