"""
Form Filler POC - Multi-Agent System for Automated Form Filling

This POC demonstrates a multi-agent architecture inspired by Droidrun,
using browser-use for web automation.

Architecture:
- ManagerAgent: High-level planning and task decomposition
- ExecutorAgent: Breaks down plans into atomic browser actions
- FillerAgent: Uses memory to fill form fields with user data
- FormFillerWorkflow: Orchestrates the multi-agent system
"""

from form_filler_poc.services.state import FormFillerState
from form_filler_poc.services.memory import MemoryStore
from form_filler_poc.agents.manager_agent import ManagerAgent
from form_filler_poc.agents.executor_agent import ExecutorAgent
from form_filler_poc.agents.filler_agent import FillerAgent
from form_filler_poc.services.workflow import FormFillerWorkflow

__all__ = [
    "FormFillerState",
    "MemoryStore",
    "ManagerAgent",
    "ExecutorAgent",
    "FillerAgent",
    "FormFillerWorkflow",
]

