"""
FillerAgent - Memory-aware form field filling agent.

Uses llama-index Workflow pattern. This agent:
- Uses the UserMemoryStore to find relevant user data (per-user vector DB)
- Determines the best value to fill for a given form field
- Handles field-specific logic (formatting, validation hints)
"""

import logging
import re
from typing import TYPE_CHECKING, Optional, Dict, Any, List

from llama_index.core.llms import LLM, ChatMessage, MessageRole
from llama_index.core.workflow import Context, StartEvent, StopEvent, Workflow, step, Event
from pydantic import Field

if TYPE_CHECKING:
	from form_filler_poc.services.user_memory import UserMemoryStore

logger = logging.getLogger(__name__)


# ============ Events ============

class FillerInputEvent(Event):
    """Input event to start filler."""
    field_info: Dict[str, Any] = Field(default_factory=dict)


class FillerContextEvent(Event):
    """Context prepared for LLM call."""
    messages: List[Dict[str, str]] = Field(default_factory=list)
    memory_matches: List[Any] = Field(default_factory=list)  # Can be tuples or dicts


class FillerResponseEvent(Event):
    """LLM response received."""
    response: str = ""


# ============ Prompts ============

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


class FillerAgent(Workflow):
    """
    Memory-aware agent using llama-index Workflow.

    Uses semantic search over per-user vector database to find the best value
    for each form field.
    """

    def __init__(
        self,
        memory_store: "UserMemoryStore",
        user_id: str,
        llm: LLM,
        timeout: float = 30.0,
        **kwargs
    ):
        super().__init__(timeout=timeout, **kwargs)
        self.memory = memory_store
        self.user_id = user_id
        self.llm = llm
        logger.info(f"FillerAgent (Workflow) initialized for user: {user_id}")

    @step
    async def prepare_context(
        self, ctx: Context, ev: StartEvent
    ) -> FillerContextEvent:
        """Prepare context with memory search."""
        field_info = ev.get("field_info", {})

        # Build search query
        search_query = self._build_search_query(field_info)

        # Determine section from field context if available
        section = field_info.get("section")

        # Query memory for relevant data using the new API
        memory_matches = self.memory.query_user_data(
            user_id=self.user_id,
            field_description=search_query,
            section=section,
            n_results=3
        )

        # Get all user data for context
        all_data = self._get_all_user_data()

        prompt = FILLER_SYSTEM_PROMPT.format(
            field_label=field_info.get("label", "Unknown"),
            field_type=field_info.get("type", "text"),
            field_placeholder=field_info.get("placeholder", ""),
            current_value=field_info.get("value", ""),
            memory_matches=self._format_memory_matches(memory_matches),
            all_user_data=self._format_all_data(all_data),
        )

        messages = [
            {"role": "system", "content": "You are a form field value selector."},
            {"role": "user", "content": prompt},
        ]

        return FillerContextEvent(messages=messages, memory_matches=memory_matches)

    @step
    async def get_response(
        self, ctx: Context, ev: FillerContextEvent
    ) -> FillerResponseEvent:
        """Get LLM response."""
        logger.debug("📝 Filler looking up value...")

        chat_messages = [
            ChatMessage(role=MessageRole(m["role"]), content=m["content"])
            for m in ev.messages
        ]

        try:
            response = await self.llm.achat(chat_messages)
            return FillerResponseEvent(response=response.message.content)
        except Exception as e:
            logger.error(f"FillerAgent LLM error: {e}")
            return FillerResponseEvent(response=f"ERROR: {e}")

    @step
    async def process_response(
        self, ctx: Context, ev: FillerResponseEvent
    ) -> StopEvent:
        """Parse response and return value."""
        result = self._parse_response(ev.response)
        return StopEvent(result=result)

    def _build_search_query(self, field_info: Dict[str, Any]) -> str:
        parts = []
        if field_info.get("label"):
            parts.append(field_info["label"])
        if field_info.get("name"):
            parts.append(field_info["name"])
        if field_info.get("placeholder"):
            parts.append(field_info["placeholder"])
        return " ".join(parts) if parts else "unknown field"

    def _get_all_user_data(self) -> Dict[str, str]:
        """Get all user data from memory."""
        # Use the new API to get all user data organized by section
        all_data = self.memory.get_all_user_data(self.user_id)
        # Flatten sections into a single dict
        flat_data = {}
        for section, section_data in all_data.items():
            for key, value in section_data.items():
                flat_data[f"{section}.{key}"] = value
        return flat_data

    def _format_memory_matches(self, matches: list) -> str:
        """Format memory matches from the new API format."""
        if not matches:
            return "No matches found"
        lines = []
        # New API returns list of dicts with field_name, value, section, confidence
        for match in matches:
            if isinstance(match, dict):
                field_name = match.get("field_name", "unknown")
                value = match.get("value", "")
                section = match.get("section", "")
                confidence = match.get("confidence", "")
                lines.append(f"- {section}.{field_name}: {value} ({confidence})")
            else:
                # Fallback for old tuple format
                text, meta = match
                key = meta.get("key", "unknown")
                value = meta.get("value", text)
                lines.append(f"- {key}: {value}")
        return "\n".join(lines)

    def _format_all_data(self, data: Dict[str, str]) -> str:
        if not data:
            return "No user data available"
        return "\n".join([f"- {k}: {v}" for k, v in data.items()])

    def _parse_response(self, content: str) -> Dict[str, Any]:
        result = {"value": "", "confidence": "low", "no_match": False, "reasoning": "", "error": None}

        if content.startswith("ERROR:"):
            result["error"] = content
            result["no_match"] = True
            return result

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

