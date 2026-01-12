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
from langchain_core.language_models.chat_models import BaseChatModel

from form_filler_poc.state import FormFillerState
from form_filler_poc.user_memory import UserMemoryStore
from form_filler_poc.events import (
    StartFormFillEvent,
    ManagerPlanEvent,
    ExecutorActionEvent,
    FillerValueEvent,
    ActionResultEvent,
    WorkflowCompleteEvent,
)
from form_filler_poc.agents.manager_agent import ManagerAgent
from form_filler_poc.agents.executor_agent import ExecutorAgent
from form_filler_poc.agents.filler_agent import FillerAgent

logger = logging.getLogger(__name__)


class FormFillerWorkflow(Workflow):
    """
    llama-index Workflow that orchestrates the multi-agent form filling system.

    Event Flow:
    StartEvent → ManagerPlanEvent → ExecutorActionEvent → [FillerValueEvent] → ActionResultEvent → loop

    Architecture:
    1. ManagerAgent creates high-level plan
    2. ExecutorAgent determines specific browser actions
    3. FillerAgent provides values from per-user vector memory
    4. browser-use executes the actions
    """

    def __init__(
        self,
        llm: BaseChatModel,
        memory_store: UserMemoryStore,
        user_id: str,
        max_steps: int = 30,
        **kwargs,
    ):
        """
        Initialize the FormFillerWorkflow.

        Args:
            llm: LangChain-compatible chat model
            memory_store: UserMemoryStore with user's data
            user_id: ID of the user whose data to use
            max_steps: Maximum number of steps before stopping
        """
        super().__init__(**kwargs)

        self.llm = llm
        self.memory_store = memory_store
        self.user_id = user_id
        self.max_steps = max_steps

        # Initialize agents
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
        # Get configuration from the start event data
        start_data = ev.dict() if hasattr(ev, 'dict') else {}
        url = start_data.get('url', '')
        instruction = start_data.get('instruction', 'Fill out the form')

        # Initialize state in context
        state = FormFillerState(
            user_id=self.user_id,
            target_url=url,
            instruction=instruction,
        )
        await ctx.set("state", state)
        await ctx.set("step_count", 0)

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
        state: FormFillerState = await ctx.get("state")
        step_count = await ctx.get("step_count", 0)

        # Check stopping conditions
        if state.should_stop():
            return WorkflowCompleteEvent(
                success=state.success,
                summary=state.get_summary(),
                actions_taken=len(state.action_history)
            )

        if step_count >= self.max_steps:
            return WorkflowCompleteEvent(
                success=False,
                summary=f"Stopped after {step_count} steps (max reached)",
                actions_taken=len(state.action_history)
            )

        # Get user data fields for planning context
        user_data_fields = list(self.memory_store.get_all_user_data(self.user_id).keys())

        # Ask manager for next plan
        plan_result = await self.manager.plan(state, user_data_fields)

        if plan_result.get("is_complete"):
            state.is_complete = True
            state.success = True
            state.final_answer = plan_result.get("summary", "Form filled")
            await ctx.set("state", state)

            return WorkflowCompleteEvent(
                success=True,
                summary=plan_result.get("summary", "Form filled successfully"),
                actions_taken=len(state.action_history)
            )

        # Update state with new plan
        state.plan = plan_result.get("plan", "")
        state.current_subgoal = plan_result.get("next_subgoal", "")
        await ctx.set("state", state)

        logger.info(f"📋 Plan step {step_count + 1}: {state.current_subgoal}")

        return ManagerPlanEvent(
            plan=state.plan,
            subgoal=state.current_subgoal,
            is_complete=False
        )

    @step
    async def executor_step(self, ctx: Context, ev: ManagerPlanEvent) -> ExecutorActionEvent:
        """
        Executor step: Determine specific browser action for subgoal.
        """
        if ev.is_complete:
            return ExecutorActionEvent(action="done", needs_memory_lookup=False)

        state: FormFillerState = await ctx.get("state")
        state.current_subgoal = ev.subgoal
        await ctx.set("state", state)

        # Get action from executor
        action_result = await self.executor.get_action(state)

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
        state: FormFillerState = await ctx.get("state")
        step_count = await ctx.get("step_count", 0)

        value = ev.value

        # If we need to look up a value from memory
        if ev.needs_memory_lookup and ev.action in ["type", "input", "fill"]:
            field_info = {
                "label": state.current_subgoal,
                "selector": ev.selector,
                "type": "text"
            }
            fill_result = await self.filler.get_field_value(field_info)

            if not fill_result.get("no_match"):
                value = fill_result.get("value", "")
                logger.info(f"📝 Filler found value: {value} (confidence: {fill_result.get('confidence')})")
            else:
                logger.warning(f"⚠️ No matching value found for: {state.current_subgoal}")

        # Record the action
        action_record = {
            "action": ev.action,
            "selector": ev.selector,
            "value": value,
            "subgoal": state.current_subgoal,
        }

        # In a full implementation, we'd execute via browser-use here
        # For now, just record it
        state.add_action(action_record, "recorded", True)
        state.step_number += 1

        if ev.action == "type" and ev.selector:
            state.mark_field_filled(ev.selector)

        await ctx.set("state", state)
        await ctx.set("step_count", step_count + 1)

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
        state: FormFillerState = await ctx.get("state")

        logger.info(f"✅ Workflow complete: {ev.summary}")
        logger.info(f"   Actions: {ev.actions_taken}, Success: {ev.success}")

        return StopEvent(result={
            "success": ev.success,
            "summary": ev.summary,
            "actions_taken": ev.actions_taken,
            "filled_fields": state.filled_fields if state else [],
            "state": state.model_dump() if state else {},
        })

