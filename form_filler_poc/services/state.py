"""
Shared state model for the Form Filler multi-agent system.

Inspired by Droidrun's DroidAgentState pattern - provides a shared state
that all agents can read from and write to.
"""

from pydantic import BaseModel, ConfigDict, Field
from typing import List, Dict, Any, Optional


class FormFillerState(BaseModel):
    """
    State model for FormFiller workflow - shared across all agents.
    
    This follows the Droidrun pattern of having a single shared state
    that all agents can access and modify.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    # ========================================================================
    # User & Task Context
    # ========================================================================
    user_id: str = ""  # Unique user identifier for memory lookup
    instruction: str = ""  # The user's goal/instruction
    target_url: str = ""  # URL of the form to fill
    step_number: int = 0  # Current step in the workflow
    max_steps: int = 30  # Maximum steps before stopping

    # ========================================================================
    # Page State (current)
    # ========================================================================
    page_content: str = ""  # Current page HTML/text content
    page_url: str = ""  # Current page URL
    page_title: str = ""  # Current page title
    form_fields: List[Dict[str, Any]] = Field(default_factory=list)  # Detected form fields
    filled_fields: List[str] = Field(default_factory=list)  # Selectors of filled fields
    screenshot: Optional[bytes] = None  # Current screenshot

    # ========================================================================
    # Planning State (Manager sets these)
    # ========================================================================
    plan: str = ""  # Current high-level plan
    current_subgoal: str = ""  # Current subgoal for Executor
    progress_summary: str = ""  # Cumulative progress summary

    # ========================================================================
    # Action Tracking
    # ========================================================================
    action_history: List[Dict[str, Any]] = Field(default_factory=list)
    last_action: Dict[str, Any] = Field(default_factory=dict)
    last_action_result: str = ""
    action_outcomes: List[bool] = Field(default_factory=list)
    error_descriptions: List[str] = Field(default_factory=list)

    # ========================================================================
    # Memory (user data for form filling)
    # ========================================================================
    user_data: Dict[str, str] = Field(default_factory=dict)  # Key-value user data
    memory_context: str = ""  # Retrieved memory context for current field

    # ========================================================================
    # Completion State
    # ========================================================================
    is_complete: bool = False
    final_answer: str = ""
    success: bool = False

    # ========================================================================
    # Error Handling
    # ========================================================================
    error_count: int = 0
    max_errors: int = 3
    last_error: str = ""

    def add_action(self, action: Dict[str, Any], result: str, success: bool, error: str = ""):
        """Record an action and its outcome."""
        self.action_history.append(action)
        self.last_action = action
        self.last_action_result = result
        self.action_outcomes.append(success)
        self.error_descriptions.append(error)
        
        if not success:
            self.error_count += 1
            self.last_error = error

    def get_recent_actions(self, n: int = 5) -> List[Dict[str, Any]]:
        """Get the last n actions with their outcomes."""
        actions = []
        for i in range(-min(n, len(self.action_history)), 0):
            actions.append({
                "action": self.action_history[i],
                "success": self.action_outcomes[i] if i < len(self.action_outcomes) else None,
                "error": self.error_descriptions[i] if i < len(self.error_descriptions) else "",
            })
        return actions

    def mark_field_filled(self, selector: str) -> None:
        """Mark a field as filled."""
        if selector not in self.filled_fields:
            self.filled_fields.append(selector)

    def should_stop(self) -> bool:
        """Check if we should stop the workflow."""
        if self.is_complete:
            return True
        if self.step_number >= self.max_steps:
            return True
        if self.error_count >= self.max_errors:
            return True
        return False

    def get_summary(self) -> str:
        """Get a summary of the workflow execution."""
        status = "✅ Success" if self.success else "❌ Failed"
        return (
            f"{status}\n"
            f"Steps: {self.step_number}, "
            f"Fields filled: {len(self.filled_fields)}, "
            f"Errors: {self.error_count}"
        )

