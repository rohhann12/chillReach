"""
Events for the Form Filler Workflow.

Following llama-index workflow pattern - events determine which step runs next.
"""

from llama_index.core.workflow import Event
from typing import Dict, Any, Optional


class StartFormFillEvent(Event):
    """Initial event to start the form filling workflow."""
    url: str
    instruction: str
    user_id: str


class ManagerPlanEvent(Event):
    """Event from Manager with plan and next subgoal."""
    plan: str
    subgoal: str
    is_complete: bool = False
    summary: str = ""


class ExecutorActionEvent(Event):
    """Event from Executor with action to perform."""
    action: str  # navigate, click, type, select, scroll, wait, submit
    selector: str = ""
    value: str = ""
    needs_memory_lookup: bool = False  # True if we need FillerAgent


class FillerValueEvent(Event):
    """Event from Filler with value to fill."""
    field_selector: str
    value: str
    confidence: str  # high, medium, low


class ActionResultEvent(Event):
    """Event after browser action is executed."""
    success: bool
    result: str
    error: str = ""


class PageStateEvent(Event):
    """Event with updated page state after action."""
    page_url: str
    page_content: str
    form_fields: list


class WorkflowCompleteEvent(Event):
    """Final event when workflow completes."""
    success: bool
    summary: str
    actions_taken: int

