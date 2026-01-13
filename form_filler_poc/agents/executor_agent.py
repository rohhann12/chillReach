"""
ExecutorAgent - Action execution agent for form filling.

Uses llama-index Workflow pattern (like Droidrun). This agent:
- Takes a subgoal from the ManagerAgent
- Analyzes the current page state
- Selects and returns the appropriate browser action
"""

import logging
import re
from typing import Dict, Any, List, Optional

from llama_index.core.llms import LLM, ChatMessage, MessageRole
from llama_index.core.workflow import Context, StartEvent, StopEvent, Workflow, step, Event
from pydantic import Field

logger = logging.getLogger(__name__)


# ============ Events ============

class ExecutorInputEvent(Event):
    """Input event to start executor."""
    state: Dict[str, Any] = Field(default_factory=dict)


class ExecutorContextEvent(Event):
    """Context prepared for LLM call."""
    messages: List[Dict[str, str]] = Field(default_factory=list)


class ExecutorResponseEvent(Event):
    """LLM response received."""
    response: str = ""


# ============ Prompts ============

EXECUTOR_SYSTEM_PROMPT = """You are an action execution agent for browser automation.

Your role is to:
1. Take a specific subgoal
2. Analyze the current page state
3. Select the appropriate browser action to achieve the subgoal

Current Subgoal: {subgoal}

Available Actions:
- navigate(url): Navigate to a URL
- click(selector): Click on an element
- type(selector, text): Type text into an input field
- select(selector, value): Select an option from a dropdown
- wait(seconds): Wait for a specified time
- scroll(direction): Scroll the page (up/down)
- submit(): Submit the current form

Current Page URL: {page_url}
Page Content (truncated):
{page_content}

Form Fields:
{form_fields}

Recent Actions:
{recent_actions}

Respond with exactly ONE action in this format:
<action>action_name</action>
<selector>CSS selector or XPath (if needed)</selector>
<value>value to use (if needed)</value>
<reasoning>Why this action achieves the subgoal</reasoning>
"""


class ExecutorAgent(Workflow):
    """
    Action execution agent using llama-index Workflow.

    Steps: prepare_context -> get_response -> process_response
    """

    def __init__(self, llm: LLM, timeout: float = 30.0, **kwargs):
        super().__init__(timeout=timeout, **kwargs)
        self.llm = llm
        logger.info("ExecutorAgent (Workflow) initialized")

    @step
    async def prepare_context(
        self, ctx: Context, ev: StartEvent
    ) -> ExecutorContextEvent:
        """Prepare context for LLM call."""
        state = ev.get("state", {})

        prompt = EXECUTOR_SYSTEM_PROMPT.format(
            subgoal=state.get("current_subgoal", ""),
            page_url=state.get("page_url", ""),
            page_content=state.get("page_content", "")[:3000] or "Not loaded",
            form_fields=self._format_form_fields(state.get("form_fields", [])),
            recent_actions=self._format_recent_actions(state.get("action_history", [])[-3:]),
        )

        messages = [
            {"role": "system", "content": "You are a browser automation action selector."},
            {"role": "user", "content": prompt},
        ]

        return ExecutorContextEvent(messages=messages)

    @step
    async def get_response(
        self, ctx: Context, ev: ExecutorContextEvent
    ) -> ExecutorResponseEvent:
        """Get LLM response."""
        logger.debug("⚡ Executor selecting action...")

        chat_messages = [
            ChatMessage(role=MessageRole(m["role"]), content=m["content"])
            for m in ev.messages
        ]

        try:
            response = await self.llm.achat(chat_messages)
            return ExecutorResponseEvent(response=response.message.content)
        except Exception as e:
            logger.error(f"ExecutorAgent LLM error: {e}")
            return ExecutorResponseEvent(response=f"ERROR: {e}")

    @step
    async def process_response(
        self, ctx: Context, ev: ExecutorResponseEvent
    ) -> StopEvent:
        """Parse response and return action."""
        result = self._parse_response(ev.response)
        return StopEvent(result=result)

    def _format_form_fields(self, fields: list) -> str:
        if not fields:
            return "No form fields detected"
        lines = []
        for f in fields:
            selector = f.get("selector", f.get("id", f.get("name", "unknown")))
            field_type = f.get("type", "text")
            label = f.get("label", "")
            lines.append(f"- {label or selector}: type={field_type}, selector={selector}")
        return "\n".join(lines)

    def _format_recent_actions(self, actions: list) -> str:
        """Format recent actions for prompt.

        Handles both raw action_history (list of action dicts) and
        get_recent_actions output (list of {action, success, error} dicts).
        """
        if not actions:
            return "No recent actions"
        lines = []
        for a in actions:
            if isinstance(a, dict):
                # Check if this is a wrapped action from get_recent_actions
                if "action" in a and isinstance(a.get("action"), dict):
                    status = "✓" if a.get("success") else "✗"
                    action_dict = a.get("action", {})
                    lines.append(f"{status} {action_dict.get('action', 'unknown')}")
                else:
                    # Raw action dict from action_history
                    lines.append(f"- {a.get('action', 'unknown')}: {a.get('selector', '')}")
            else:
                lines.append(f"- {a}")
        return "\n".join(lines)

    def _parse_response(self, content: str) -> Dict[str, Any]:
        result = {"action": "", "selector": "", "value": "", "reasoning": "", "error": None}

        if content.startswith("ERROR:"):
            result["error"] = content
            result["action"] = "wait"
            result["value"] = "1"
            return result

        action_match = re.search(r"<action>(.*?)</action>", content, re.DOTALL)
        if action_match:
            result["action"] = action_match.group(1).strip()

        selector_match = re.search(r"<selector>(.*?)</selector>", content, re.DOTALL)
        if selector_match:
            result["selector"] = selector_match.group(1).strip()

        value_match = re.search(r"<value>(.*?)</value>", content, re.DOTALL)
        if value_match:
            result["value"] = value_match.group(1).strip()

        reasoning_match = re.search(r"<reasoning>(.*?)</reasoning>", content, re.DOTALL)
        if reasoning_match:
            result["reasoning"] = reasoning_match.group(1).strip()

        return result

