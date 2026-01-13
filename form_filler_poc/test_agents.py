"""
Unit tests for the agents without external dependencies.
Tests the LLM parsing logic with mock responses.

Uses llama-index Workflow pattern.
"""

import asyncio
import logging
import sys
from unittest.mock import MagicMock, AsyncMock

# Block chromadb imports during test to avoid model download
sys.modules['chromadb'] = MagicMock()
sys.modules['chromadb.config'] = MagicMock()

from llama_index.core.llms import ChatResponse, ChatMessage

logging.basicConfig(level=logging.INFO, format="%(levelname)-8s %(message)s")
logger = logging.getLogger(__name__)


def create_mock_llm(response_content: str):
    """Create a mock LLM that returns a fixed response."""
    mock = MagicMock()

    async def mock_achat(messages):
        response = MagicMock()
        response.message = MagicMock()
        response.message.content = response_content
        return response

    mock.achat = mock_achat
    return mock


async def test_manager_parsing():
    """Test ManagerAgent response parsing."""
    from form_filler_poc.agents.manager_agent import ManagerAgent

    llm = create_mock_llm("""
<plan>
1. Navigate to form
2. Fill name field
3. Fill email field
</plan>
<next_subgoal>Fill the email input field</next_subgoal>
<reasoning>Email is required and we have the user's email</reasoning>
""")

    manager = ManagerAgent(llm=llm)

    # Create state dict for workflow
    state = {
        "instruction": "Fill the form",
        "target_url": "http://localhost:8080/test_form.html",
        "page_content": "Form page content",
        "form_fields": [],
        "action_history": [],
        "progress_summary": "Started form filling",
    }

    result = await manager.run(state=state, user_data_fields=["email", "name", "phone"])

    assert "next_subgoal" in result
    assert "email" in result["next_subgoal"].lower()
    logger.info(f"✅ ManagerAgent test passed: {result}")


async def test_executor_parsing():
    """Test ExecutorAgent response parsing."""
    from form_filler_poc.agents.executor_agent import ExecutorAgent

    llm = create_mock_llm("""
<action>type</action>
<selector>input[name="email"]</selector>
<value></value>
<reasoning>Need to type into the email field</reasoning>
""")

    executor = ExecutorAgent(llm=llm)

    # Create state dict for workflow
    state = {
        "current_subgoal": "Fill the email field",
        "page_url": "http://localhost:8080/test_form.html",
        "page_content": "Form page content",
        "form_fields": [],
        "action_history": [],
    }

    result = await executor.run(state=state)

    assert result["action"] == "type"
    assert "email" in result["selector"]
    logger.info(f"✅ ExecutorAgent test passed: {result}")


async def test_filler_parsing():
    """Test FillerAgent response parsing."""
    from form_filler_poc.agents.filler_agent import FillerAgent

    llm = create_mock_llm("""
<value>r@r.com</value>
<confidence>high</confidence>
<reasoning>Found exact match for email in user data</reasoning>
""")

    # Create mock memory store
    memory_store = MagicMock()
    memory_store.query.return_value = [
        ("email: r@r.com", {"key": "email", "value": "r@r.com"})
    ]

    filler = FillerAgent(memory_store=memory_store, user_id="test_user", llm=llm)

    field_info = {"label": "Email Address", "type": "email"}
    result = await filler.run(field_info=field_info)

    assert result["value"] == "r@r.com"
    assert result["confidence"] == "high"
    logger.info(f"✅ FillerAgent test passed: {result}")


async def test_filler_no_match():
    """Test FillerAgent when no match is found."""
    from form_filler_poc.agents.filler_agent import FillerAgent

    llm = create_mock_llm("""
<no_match>true</no_match>
<reasoning>No SSN in user data</reasoning>
""")

    memory_store = MagicMock()
    memory_store.query.return_value = []

    filler = FillerAgent(memory_store=memory_store, user_id="test_user", llm=llm)

    result = await filler.run(field_info={"label": "SSN"})

    assert result["no_match"] == True
    logger.info(f"✅ FillerAgent no_match test passed: {result}")


async def main():
    """Run all agent tests."""
    logger.info("🧪 Running agent unit tests...\n")
    
    await test_manager_parsing()
    await test_executor_parsing()
    await test_filler_parsing()
    await test_filler_no_match()
    
    logger.info("\n✅ All agent tests passed!")


if __name__ == "__main__":
    asyncio.run(main())

