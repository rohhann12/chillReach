"""
ExecutorAgent - Action execution agent for form filling.

Inspired by Droidrun's ExecutorAgent pattern. This agent:
- Takes a subgoal from the ManagerAgent
- Analyzes the current page state
- Selects and returns the appropriate browser action
"""

import logging
from typing import TYPE_CHECKING, Dict, Any
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.language_models.chat_models import BaseChatModel

if TYPE_CHECKING:
    from form_filler_poc.state import FormFillerState

logger = logging.getLogger(__name__)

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


class ExecutorAgent:
    """
    Action execution agent that selects browser actions.
    
    Takes a subgoal from the ManagerAgent and determines the
    specific browser action needed to achieve it.
    """

    def __init__(self, llm: BaseChatModel):
        """
        Initialize the ExecutorAgent.

        Args:
            llm: LangChain-compatible chat model (Gemini, OpenAI, etc.)
        """
        self.llm = llm
        logger.info("ExecutorAgent initialized")

    async def get_action(self, state: "FormFillerState") -> Dict[str, Any]:
        """
        Determine the next action based on the current subgoal.
        
        Args:
            state: Current FormFillerState with subgoal set
            
        Returns:
            Dict with 'action', 'selector', 'value', and 'reasoning'
        """
        prompt = EXECUTOR_SYSTEM_PROMPT.format(
            subgoal=state.current_subgoal,
            page_url=state.page_url,
            page_content=state.page_content[:3000] if state.page_content else "Not loaded",
            form_fields=self._format_form_fields(state.form_fields),
            recent_actions=self._format_recent_actions(state.get_recent_actions(3)),
        )

        messages = [
            SystemMessage(content="You are a browser automation action selector."),
            HumanMessage(content=prompt),
        ]

        try:
            response = await self.llm.ainvoke(messages)
            return self._parse_response(response.content)
        except Exception as e:
            logger.error(f"ExecutorAgent error: {e}")
            return {
                "action": "wait",
                "selector": "",
                "value": "1",
                "reasoning": f"Error occurred: {e}",
                "error": str(e),
            }

    def _format_form_fields(self, fields: list) -> str:
        """Format form fields for the prompt."""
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
        """Format recent actions for context."""
        if not actions:
            return "No recent actions"
        lines = []
        for a in actions:
            status = "✓" if a.get("success") else "✗"
            action = a.get("action", {})
            lines.append(f"{status} {action.get('action', 'unknown')}")
        return "\n".join(lines)

    def _parse_response(self, content: str) -> Dict[str, Any]:
        """Parse the LLM response to extract action details."""
        import re
        result = {"action": "", "selector": "", "value": "", "reasoning": ""}
        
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

