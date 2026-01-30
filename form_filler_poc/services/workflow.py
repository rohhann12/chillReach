"""
FormFillerWorkflow - Main orchestration workflow for the multi-agent system.

Uses llama-index Workflow with @step decorators for event-driven execution.
Inspired by Droidrun's DroidAgent workflow pattern.

Architecture:
- ManagerAgent: Creates high-level plan, breaks into subgoals
- ExecutorAgent: Determines specific browser actions
- FillerAgent: Provides values from per-user vector memory
- browser-use: Executes browser actions
"""

import logging
from typing import Optional, Dict, Any
from llama_index.core.workflow import Workflow, StartEvent, StopEvent, step, Context
from llama_index.core.llms import LLM

from .state import FormFillerState
from .user_memory import UserMemoryStore
from .events import (
    ManagerPlanEvent,
    ExecutorActionEvent,
    ActionResultEvent,
    WorkflowCompleteEvent,
)
from form_filler_poc.agents.manager_agent import ManagerAgent
from form_filler_poc.agents.executor_agent import ExecutorAgent
from form_filler_poc.agents.filler_agent import FillerAgent
from form_filler_poc.auth_handler import AuthHandler, AuthCredentials

logger = logging.getLogger(__name__)


class FormFillerWorkflow(Workflow):
    """
    llama-index Workflow that orchestrates the multi-agent form filling system.

    Event Flow:
    StartEvent → ManagerPlanEvent → ExecutorActionEvent → ActionResultEvent → loop

    Architecture:
    1. ManagerAgent creates high-level plan
    2. ExecutorAgent determines specific browser actions
    3. FillerAgent provides values from per-user vector memory
    4. browser-use executes the actions

    State is stored as instance variables (like droidrun pattern).
    """

    def __init__(
        self,
        llm: LLM,
        memory_store: UserMemoryStore,
        user_id: str,
        max_steps: int = 30,
        timeout: float = 300.0,
        auth_email: Optional[str] = None,
        auth_password: Optional[str] = None,
        **kwargs,
    ):
        """
        Initialize the FormFillerWorkflow.

        Args:
            llm: llama-index LLM instance
            memory_store: UserMemoryStore with user's data
            user_id: ID of the user whose data to use
            max_steps: Maximum number of steps before stopping
            timeout: Workflow timeout in seconds
            auth_email: Email for sign-in (if authentication required)
            auth_password: Password for sign-in (optional)
        """
        super().__init__(timeout=timeout, **kwargs)

        self.llm = llm
        self.memory_store = memory_store
        self.user_id = user_id
        self.max_steps = max_steps

        # State stored as instance variable (like droidrun)
        self.state: Optional[FormFillerState] = None
        self.step_count: int = 0

        # Initialize auth handler if email provided
        self.auth_handler: Optional[AuthHandler] = None
        if auth_email:
            credentials = AuthCredentials(
                email=auth_email,
                password=auth_password,
                user_id=user_id
            )
            self.auth_handler = AuthHandler(credentials)
            logger.info(f"🔐 Auth handler initialized for {auth_email} (user_id: {user_id})")

        # Initialize agents (they are also Workflows)
        self.manager = ManagerAgent(llm=self.llm)
        self.executor = ExecutorAgent(llm=self.llm)
        self.filler = FillerAgent(
            memory_store=self.memory_store,
            user_id=self.user_id,
            llm=self.llm
        )

        logger.info(f"FormFillerWorkflow initialized for user: {user_id}")

    # =========================================================================
    # Workflow Steps (using llama-index @step decorator)
    # =========================================================================

    @step
    async def start(self, ctx: Context, ev: StartEvent) -> ManagerPlanEvent:
        """
        Entry point: Initialize state and trigger planning.
        Accepts StartEvent and returns ManagerPlanEvent.
        """
        # Get configuration from the start event
        url = ev.get("url", "")
        instruction = ev.get("instruction", "Fill out the form")

        # Initialize state as instance variable (like droidrun)
        self.state = FormFillerState(
            user_id=self.user_id,
            target_url=url,
            instruction=instruction,
        )
        self.step_count = 0

        logger.info(f"🚀 Starting form fill workflow for: {url}")

        # Trigger manager planning
        return ManagerPlanEvent(
            plan="",
            subgoal="Navigate to the form and analyze it",
            is_complete=False
        )

    @step
    async def manager_step(self, ctx: Context, ev: ActionResultEvent) -> ManagerPlanEvent | WorkflowCompleteEvent:
        """
        Manager step: Analyze state and create/update plan.
        Called after each action result.
        """
        # Check stopping conditions
        if self.state.should_stop():
            return WorkflowCompleteEvent(
                success=self.state.success,
                summary=self.state.get_summary(),
                actions_taken=len(self.state.action_history)
            )

        if self.step_count >= self.max_steps:
            return WorkflowCompleteEvent(
                success=False,
                summary=f"Stopped after {self.step_count} steps (max reached)",
                actions_taken=len(self.state.action_history)
            )

        # Get user data fields for planning context
        user_data = self._get_user_data_fields()

        # Build state dict for manager workflow
        state_dict = {
            "instruction": self.state.instruction,
            "target_url": self.state.target_url,
            "page_content": self.state.page_content,
            "form_fields": self.state.form_fields,
            "action_history": self.state.action_history,
            "progress_summary": self.state.progress_summary,
        }

        # Run manager workflow
        plan_result = await self.manager.run(state=state_dict, user_data_fields=user_data)

        if plan_result.get("is_complete"):
            self.state.is_complete = True
            self.state.success = True
            self.state.final_answer = plan_result.get("summary", "Form filled")

            return WorkflowCompleteEvent(
                success=True,
                summary=plan_result.get("summary", "Form filled successfully"),
                actions_taken=len(self.state.action_history)
            )

        # Update state with new plan
        self.state.plan = plan_result.get("plan", "")
        self.state.current_subgoal = plan_result.get("next_subgoal", "")

        logger.info(f"📋 Plan step {self.step_count + 1}: {self.state.current_subgoal}")

        return ManagerPlanEvent(
            plan=self.state.plan,
            subgoal=self.state.current_subgoal,
            is_complete=False
        )

    def _get_user_data_fields(self) -> list:
        """Get list of user data field names from memory."""
        all_data = self.memory_store.get_all_user_data(self.user_id)
        fields = []
        for section, section_data in all_data.items():
            for field_name in section_data.keys():
                fields.append(f"{section}.{field_name}")
        return fields

    @step
    async def executor_step(self, ctx: Context, ev: ManagerPlanEvent) -> ExecutorActionEvent:
        """
        Executor step: Determine specific browser action for subgoal.
        """
        if ev.is_complete:
            return ExecutorActionEvent(action="done", needs_memory_lookup=False)

        self.state.current_subgoal = ev.subgoal

        # Build state dict for executor workflow
        state_dict = {
            "current_subgoal": self.state.current_subgoal,
            "page_url": self.state.page_url,
            "page_content": self.state.page_content,
            "form_fields": self.state.form_fields,
            "action_history": self.state.action_history,
        }

        # Run executor workflow
        action_result = await self.executor.run(state=state_dict)

        # Check if this action needs a value from memory
        needs_lookup = action_result.get("action") in ["type", "input", "fill"]

        logger.info(f"🎯 Action: {action_result.get('action')} → {action_result.get('selector', 'N/A')}")

        return ExecutorActionEvent(
            action=action_result.get("action", ""),
            selector=action_result.get("selector", ""),
            value=action_result.get("value", ""),
            needs_memory_lookup=needs_lookup and not action_result.get("value")
        )

    @step
    async def filler_step(self, ctx: Context, ev: ExecutorActionEvent) -> ActionResultEvent:
        """
        Filler step: Look up values from user memory if needed, then execute action.
        """
        value = ev.value

        # If we need to look up a value from memory
        if ev.needs_memory_lookup and ev.action in ["type", "input", "fill"]:
            field_info = {
                "label": self.state.current_subgoal,
                "selector": ev.selector,
                "type": "text"
            }
            # Run filler workflow
            fill_result = await self.filler.run(field_info=field_info)

            if not fill_result.get("no_match"):
                value = fill_result.get("value", "")
                logger.info(f"📝 Filler found value: {value} (confidence: {fill_result.get('confidence')})")
            else:
                logger.warning(f"⚠️ No matching value found for: {self.state.current_subgoal}")

        # Record the action
        action_record = {
            "action": ev.action,
            "selector": ev.selector,
            "value": value,
            "subgoal": self.state.current_subgoal,
        }

        # In a full implementation, we'd execute via browser-use here
        # For now, just record it
        self.state.add_action(action_record, "recorded", True)
        self.state.step_number += 1
        self.step_count += 1

        if ev.action == "type" and ev.selector:
            self.state.mark_field_filled(ev.selector)

        return ActionResultEvent(
            success=True,
            result=f"Executed {ev.action}",
            error=""
        )

    @step
    async def finish(self, ctx: Context, ev: WorkflowCompleteEvent) -> StopEvent:
        """
        Final step: Return the result.
        """
        logger.info(f"✅ Workflow complete: {ev.summary}")
        logger.info(f"   Actions: {ev.actions_taken}, Success: {ev.success}")

        return StopEvent(result={
            "success": ev.success,
            "summary": ev.summary,
            "actions_taken": ev.actions_taken,
            "filled_fields": self.state.filled_fields if self.state else [],
            "state": self.state.model_dump() if self.state else {},
        })