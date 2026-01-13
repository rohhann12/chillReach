"""
ManagerAgent - High-level planning agent for form filling.

Uses llama-index Workflow pattern (like Droidrun). This agent:
- Analyzes the current page state
- Creates a high-level plan for filling the form
- Breaks down the task into subgoals for the ExecutorAgent
"""

import logging
import re
from typing import Optional, List, Dict, Any

from llama_index.core.llms import LLM, ChatMessage, MessageRole
from llama_index.core.workflow import Context, StartEvent, StopEvent, Workflow, step, Event
from pydantic import Field

logger = logging.getLogger(__name__)


# ============ Events ============

class ManagerInputEvent(Event):
    """Input event to start manager planning."""
    state: Dict[str, Any] = Field(default_factory=dict)
    user_data_fields: List[str] = Field(default_factory=list)


class ManagerContextEvent(Event):
    """Context prepared for LLM call."""
    messages: List[Dict[str, str]] = Field(default_factory=list)


class ManagerResponseEvent(Event):
    """LLM response received."""
    response: str = ""


class ManagerOutputEvent(Event):
    """Final parsed output from manager."""
    plan: str = ""
    next_subgoal: str = ""
    is_complete: bool = False
    summary: str = ""
    error: Optional[str] = None


# ============ Prompts ============

MANAGER_SYSTEM_PROMPT = """You are a planning agent for automated form filling.

Your role is to:
1. Analyze the current page state and form fields
2. Create a high-level plan to fill the form
3. Break down the task into specific subgoals

You have access to user data that can be used to fill form fields.

Current Task: {instruction}
Target URL: {target_url}

Available User Data Fields:
{user_data_fields}

Current Page State:
{page_content}

Detected Form Fields:
{form_fields}

Previous Actions:
{action_history}

Progress So Far:
{progress_summary}

Based on the above, provide:
1. <plan>A high-level plan with numbered steps</plan>
2. <next_subgoal>The immediate next action to take</next_subgoal>
3. <reasoning>Your reasoning for this plan</reasoning>

If the form is complete, respond with:
<complete>true</complete>
<summary>Summary of what was accomplished</summary>
"""


class ManagerAgent(Workflow):
    """
    High-level planning agent using llama-index Workflow.

    Steps: prepare_context -> get_response -> process_response
    """

    def __init__(
        self,
        llm: LLM,
        timeout: float = 60.0,
        **kwargs
    ):
        super().__init__(timeout=timeout, **kwargs)
        self.llm = llm
        logger.info("ManagerAgent (Workflow) initialized")

    @step
    async def prepare_context(
        self, ctx: Context, ev: StartEvent
    ) -> ManagerContextEvent:
        """Prepare context and build messages for LLM."""
        # Get state from event
        state = ev.get("state", {})
        user_data_fields = ev.get("user_data_fields", [])

        # Build prompt
        prompt = MANAGER_SYSTEM_PROMPT.format(
            instruction=state.get("instruction", ""),
            target_url=state.get("target_url", ""),
            user_data_fields=", ".join(user_data_fields) if user_data_fields else "None",
            page_content=state.get("page_content", "")[:2000] or "Not loaded yet",
            form_fields=self._format_form_fields(state.get("form_fields", [])),
            action_history=self._format_action_history(state.get("action_history", [])),
            progress_summary=state.get("progress_summary") or "No progress yet",
        )

        messages = [
            {"role": "system", "content": "You are a planning agent for form filling automation."},
            {"role": "user", "content": prompt},
        ]

        return ManagerContextEvent(messages=messages)

    @step
    async def get_response(
        self, ctx: Context, ev: ManagerContextEvent
    ) -> ManagerResponseEvent:
        """Get LLM response."""
        logger.debug("🧠 Manager thinking about the plan...")

        # Convert to ChatMessage
        chat_messages = [
            ChatMessage(role=MessageRole(m["role"]), content=m["content"])
            for m in ev.messages
        ]

        try:
            response = await self.llm.achat(chat_messages)
            return ManagerResponseEvent(response=response.message.content)
        except Exception as e:
            logger.error(f"ManagerAgent LLM error: {e}")
            return ManagerResponseEvent(response=f"ERROR: {e}")

    @step
    async def process_response(
        self, ctx: Context, ev: ManagerResponseEvent
    ) -> StopEvent:
        """Parse response and return result."""
        result = self._parse_response(ev.response)
        return StopEvent(result=result)

    def _format_form_fields(self, fields: list) -> str:
        if not fields:
            return "No form fields detected"
        return "\n".join([f"- {f.get('name', 'unknown')}: {f.get('type', 'text')}" for f in fields])

    def _format_action_history(self, actions: list) -> str:
        if not actions:
            return "No previous actions"
        lines = []
        for a in actions[-5:]:  # Last 5 actions
            status = "✓" if a.get("success") else "✗"
            lines.append(f"{status} {a.get('action', {})}")
        return "\n".join(lines)

    def _parse_response(self, content: str) -> dict:
        result = {"plan": "", "next_subgoal": "", "is_complete": False, "summary": "", "error": None}

        if content.startswith("ERROR:"):
            result["error"] = content
            return result

        plan_match = re.search(r"<plan>(.*?)</plan>", content, re.DOTALL)
        if plan_match:
            result["plan"] = plan_match.group(1).strip()

        subgoal_match = re.search(r"<next_subgoal>(.*?)</next_subgoal>", content, re.DOTALL)
        if subgoal_match:
            result["next_subgoal"] = subgoal_match.group(1).strip()

        complete_match = re.search(r"<complete>(.*?)</complete>", content, re.DOTALL)
        if complete_match and complete_match.group(1).strip().lower() == "true":
            result["is_complete"] = True

        summary_match = re.search(r"<summary>(.*?)</summary>", content, re.DOTALL)
        if summary_match:
            result["summary"] = summary_match.group(1).strip()

        return result

