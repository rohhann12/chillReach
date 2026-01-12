"""
FillerAgent - Memory-aware form field filling agent.

This agent:
- Uses the UserMemoryStore to find relevant user data (per-user vector DB)
- Determines the best value to fill for a given form field
- Handles field-specific logic (formatting, validation hints)
"""

import logging
from typing import TYPE_CHECKING, Optional, Dict, Any, Union
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.language_models.chat_models import BaseChatModel

if TYPE_CHECKING:
    from form_filler_poc.state import FormFillerState
    from form_filler_poc.user_memory import UserMemoryStore

logger = logging.getLogger(__name__)

FILLER_SYSTEM_PROMPT = """You are a form field filling agent with access to user data.

Your role is to:
1. Analyze the form field that needs to be filled
2. Search the available user data for the best match
3. Return the appropriate value to fill

Form Field to Fill:
- Label: {field_label}
- Type: {field_type}
- Placeholder: {field_placeholder}
- Current Value: {current_value}

Available User Data (from memory search):
{memory_matches}

All Available User Data:
{all_user_data}

Instructions:
1. If there's a clear match in the memory search results, use that value
2. If the field type requires specific formatting (phone, date), format appropriately
3. If no match is found, respond with <no_match>true</no_match>

Respond with:
<value>The value to fill in the field</value>
<confidence>high/medium/low</confidence>
<reasoning>Why this value was chosen</reasoning>

Or if no match:
<no_match>true</no_match>
<reasoning>Why no match was found</reasoning>
"""


class FillerAgent:
    """
    Memory-aware agent that determines values for form fields.

    Uses semantic search over per-user vector database to find the best value
    for each form field.
    """

    def __init__(
        self,
        memory_store: "UserMemoryStore",
        user_id: str,
        llm: Optional[BaseChatModel] = None,
    ):
        """
        Initialize the FillerAgent.

        Args:
            memory_store: UserMemoryStore instance for per-user data
            user_id: The user whose data to use for filling
            llm: LangChain-compatible LLM instance
        """
        self.memory = memory_store
        self.user_id = user_id
        self.llm = llm
        logger.info(f"FillerAgent initialized for user: {user_id}")

    async def get_field_value(self, field_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Determine the value to fill for a form field.

        Args:
            field_info: Dict with field details (label, type, placeholder, etc.)

        Returns:
            Dict with 'value', 'confidence', 'no_match', and 'reasoning'
        """
        # Build search query from field info
        search_query = self._build_search_query(field_info)

        # Query memory for relevant data (user-specific)
        memory_matches = self.memory.query_user_data(
            user_id=self.user_id,
            field_description=search_query,
            n_results=3
        )

        # Get all user data for context
        all_data = self.memory.get_all_user_data(self.user_id)
        
        prompt = FILLER_SYSTEM_PROMPT.format(
            field_label=field_info.get("label", "Unknown"),
            field_type=field_info.get("type", "text"),
            field_placeholder=field_info.get("placeholder", ""),
            current_value=field_info.get("value", ""),
            memory_matches=self._format_memory_matches(memory_matches),
            all_user_data=self._format_all_data(all_data),
        )

        messages = [
            SystemMessage(content="You are a form field value selector."),
            HumanMessage(content=prompt),
        ]

        try:
            response = await self.llm.ainvoke(messages)
            return self._parse_response(response.content)
        except Exception as e:
            logger.error(f"FillerAgent error: {e}")
            return {
                "value": "",
                "confidence": "low",
                "no_match": True,
                "reasoning": f"Error: {e}",
            }

    def _build_search_query(self, field_info: Dict[str, Any]) -> str:
        """Build a search query from field information."""
        parts = []
        if field_info.get("label"):
            parts.append(field_info["label"])
        if field_info.get("name"):
            parts.append(field_info["name"])
        if field_info.get("placeholder"):
            parts.append(field_info["placeholder"])
        return " ".join(parts) if parts else "unknown field"

    def _format_memory_matches(self, matches: list) -> str:
        """Format memory search results."""
        if not matches:
            return "No matches found"
        return "\n".join([f"- {m['field_name']}: {m['value']}" for m in matches])

    def _format_all_data(self, data: Dict[str, str]) -> str:
        """Format all user data."""
        if not data:
            return "No user data available"
        return "\n".join([f"- {k}: {v}" for k, v in data.items()])

    def _parse_response(self, content: str) -> Dict[str, Any]:
        """Parse the LLM response."""
        import re
        result = {"value": "", "confidence": "low", "no_match": False, "reasoning": ""}
        
        no_match = re.search(r"<no_match>(.*?)</no_match>", content, re.DOTALL)
        if no_match and no_match.group(1).strip().lower() == "true":
            result["no_match"] = True
        
        value_match = re.search(r"<value>(.*?)</value>", content, re.DOTALL)
        if value_match:
            result["value"] = value_match.group(1).strip()
        
        confidence_match = re.search(r"<confidence>(.*?)</confidence>", content, re.DOTALL)
        if confidence_match:
            result["confidence"] = confidence_match.group(1).strip().lower()
        
        reasoning_match = re.search(r"<reasoning>(.*?)</reasoning>", content, re.DOTALL)
        if reasoning_match:
            result["reasoning"] = reasoning_match.group(1).strip()
        
        return result

