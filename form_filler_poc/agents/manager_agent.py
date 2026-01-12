"""
ManagerAgent - High-level planning agent for form filling.

Inspired by Droidrun's ManagerAgent pattern. This agent:
- Analyzes the current page state
- Creates a high-level plan for filling the form
- Breaks down the task into subgoals for the ExecutorAgent
"""

import logging
from typing import TYPE_CHECKING, Optional
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.language_models.chat_models import BaseChatModel

if TYPE_CHECKING:
    from form_filler_poc.state import FormFillerState

logger = logging.getLogger(__name__)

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


class ManagerAgent:
    """
    High-level planning agent that creates plans and subgoals.
    
    This agent analyzes the page state and creates a plan for filling
    the form, then provides subgoals one at a time to the ExecutorAgent.
    """

    def __init__(self, llm: BaseChatModel):
        """
        Initialize the ManagerAgent.

        Args:
            llm: LangChain-compatible chat model (Gemini, OpenAI, etc.)
        """
        self.llm = llm
        logger.info("ManagerAgent initialized")

    async def plan(self, state: "FormFillerState", user_data_fields: list[str]) -> dict:
        """
        Create or update the plan based on current state.
        
        Args:
            state: Current FormFillerState
            user_data_fields: List of available user data field names
            
        Returns:
            Dict with 'plan', 'next_subgoal', 'is_complete', and 'summary'
        """
        # Format the prompt
        prompt = MANAGER_SYSTEM_PROMPT.format(
            instruction=state.instruction,
            target_url=state.target_url,
            user_data_fields=", ".join(user_data_fields) if user_data_fields else "None",
            page_content=state.page_content[:2000] if state.page_content else "Not loaded yet",
            form_fields=self._format_form_fields(state.form_fields),
            action_history=self._format_action_history(state.get_recent_actions()),
            progress_summary=state.progress_summary or "No progress yet",
        )

        messages = [
            SystemMessage(content="You are a planning agent for form filling automation."),
            HumanMessage(content=prompt),
        ]

        try:
            response = await self.llm.ainvoke(messages)
            return self._parse_response(response.content)
        except Exception as e:
            logger.error(f"ManagerAgent error: {e}")
            return {
                "plan": "",
                "next_subgoal": "",
                "is_complete": False,
                "summary": "",
                "error": str(e),
            }

    def _format_form_fields(self, fields: list) -> str:
        """Format form fields for the prompt."""
        if not fields:
            return "No form fields detected"
        return "\n".join([f"- {f.get('name', 'unknown')}: {f.get('type', 'text')}" for f in fields])

    def _format_action_history(self, actions: list) -> str:
        """Format action history for the prompt."""
        if not actions:
            return "No previous actions"
        lines = []
        for a in actions:
            status = "✓" if a.get("success") else "✗"
            lines.append(f"{status} {a.get('action', {})}")
        return "\n".join(lines)

    def _parse_response(self, content: str) -> dict:
        """Parse the LLM response to extract plan components."""
        import re
        result = {"plan": "", "next_subgoal": "", "is_complete": False, "summary": ""}
        
        # Extract plan
        plan_match = re.search(r"<plan>(.*?)</plan>", content, re.DOTALL)
        if plan_match:
            result["plan"] = plan_match.group(1).strip()
        
        # Extract next subgoal
        subgoal_match = re.search(r"<next_subgoal>(.*?)</next_subgoal>", content, re.DOTALL)
        if subgoal_match:
            result["next_subgoal"] = subgoal_match.group(1).strip()
        
        # Check if complete
        complete_match = re.search(r"<complete>(.*?)</complete>", content, re.DOTALL)
        if complete_match and complete_match.group(1).strip().lower() == "true":
            result["is_complete"] = True
        
        # Extract summary
        summary_match = re.search(r"<summary>(.*?)</summary>", content, re.DOTALL)
        if summary_match:
            result["summary"] = summary_match.group(1).strip()
        
        return result

