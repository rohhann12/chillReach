"""
Database Logger Service - Logs agent actions and filled fields to SQLite.

This module provides functionality to:
1. Log agent actions (field fills, navigation, errors) to the database
2. Track what fields were filled for each form filling job
3. Enable visibility into agent behavior for debugging

Usage:
    from form_filler_poc.services.db_logger import AgentDBLogger

    logger = AgentDBLogger(job_id="job_123", user_id="user_456")

    # Log an action
    logger.log_action(
        action_type="FIELD_FILL",
        field_name="email",
        field_value="user@example.com",
        status="SUCCESS"
    )

    # Log a filled field
    logger.log_filled_field(
        field_name="email",
        field_label="Email Address",
        filled_value="user@example.com",
        source="chromadb",
        confidence="high"
    )
"""

import sqlite3
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
from contextlib import contextmanager

logger = logging.getLogger(__name__)

# Database path - same as main api.py
DB_PATH = Path(__file__).parent.parent / "data" / "app.db"


@contextmanager
def get_db():
    """Get database connection."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


class AgentDBLogger:
    """
    Logs agent actions and filled fields to the database.

    This provides visibility into what the agent is doing during form filling,
    enabling debugging and audit trails.
    """

    def __init__(self, job_id: str, user_id: str):
        """
        Initialize the database logger.

        Args:
            job_id: The form filling job ID
            user_id: The user ID
        """
        self.job_id = job_id
        self.user_id = user_id
        self.current_url = ""
        self.current_section = "unknown"

    def set_context(self, url: str = None, section: str = None):
        """Update the current context (URL, section)."""
        if url:
            self.current_url = url
        if section:
            self.current_section = section

    def log_action(
        self,
        action_type: str,
        field_name: str = None,
        field_value: str = None,
        status: str = None,
        error_message: str = None,
        action_data: str = None,
    ):
        """
        Log an agent action to the database.

        Args:
            action_type: Type of action (FIELD_FILL, NAVIGATION, CLICK, ERROR, etc.)
            field_name: Name of the field being acted on
            field_value: Value being filled (truncated if too long)
            status: Status of the action (SUCCESS, FAILED, SKIPPED, etc.)
            error_message: Error message if action failed
            action_data: Additional JSON data about the action
        """
        try:
            # Truncate long values
            if field_value and len(str(field_value)) > 500:
                field_value = str(field_value)[:500] + "..."

            with get_db() as conn:
                conn.execute(
                    """INSERT INTO agent_actions
                       (job_id, user_id, action_type, action_data, field_name,
                        field_value, status, error_message, page_url, page_section, timestamp)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        self.job_id,
                        self.user_id,
                        action_type,
                        action_data,
                        field_name,
                        field_value,
                        status,
                        error_message,
                        self.current_url,
                        self.current_section,
                        datetime.utcnow().isoformat()
                    )
                )
                conn.commit()
        except Exception as e:
            logger.error(f"Failed to log action to database: {e}")

    def log_filled_field(
        self,
        field_name: str,
        filled_value: str,
        field_label: str = None,
        field_type: str = None,
        source: str = "unknown",
        confidence: str = None,
    ):
        """
        Log a filled field to the database.

        Args:
            field_name: Name/identifier of the field
            filled_value: Value that was filled
            field_label: Label visible on the form
            field_type: HTML input type (text, select, checkbox, etc.)
            source: Where the value came from (chromadb, fallback, user_input)
            confidence: Confidence level of the match (high, medium, low)
        """
        try:
            # Truncate long values
            if filled_value and len(str(filled_value)) > 1000:
                filled_value = str(filled_value)[:1000] + "..."

            with get_db() as conn:
                conn.execute(
                    """INSERT INTO form_field_fills
                       (job_id, user_id, field_name, field_label, field_type,
                        filled_value, source, confidence, page_section, timestamp)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        self.job_id,
                        self.user_id,
                        field_name,
                        field_label,
                        field_type,
                        filled_value,
                        source,
                        confidence,
                        self.current_section,
                        datetime.utcnow().isoformat()
                    )
                )
                conn.commit()
        except Exception as e:
            logger.error(f"Failed to log filled field to database: {e}")

    def log_page_navigation(self, from_url: str, to_url: str, action: str = "NAVIGATE"):
        """Log a page navigation event."""
        self.log_action(
            action_type="NAVIGATION",
            status="SUCCESS",
            action_data=f'{{"from": "{from_url}", "to": "{to_url}", "action": "{action}"}}'
        )
        self.current_url = to_url

    def log_form_start(self, url: str):
        """Log the start of form filling."""
        self.current_url = url
        self.log_action(
            action_type="FORM_START",
            status="STARTED",
            action_data=f'{{"url": "{url}"}}'
        )

    def log_form_complete(self, success: bool, fields_filled: int, error: str = None):
        """Log the completion of form filling."""
        self.log_action(
            action_type="FORM_COMPLETE",
            status="SUCCESS" if success else "FAILED",
            error_message=error,
            action_data=f'{{"success": {str(success).lower()}, "fields_filled": {fields_filled}}}'
        )

    def log_error(self, error_message: str, context: str = None):
        """Log an error that occurred during form filling."""
        self.log_action(
            action_type="ERROR",
            status="FAILED",
            error_message=error_message,
            action_data=f'{{"context": "{context}"}}' if context else None
        )


# Convenience function to create a logger
def create_db_logger(job_id: str, user_id: str) -> AgentDBLogger:
    """Create a new database logger instance."""
    return AgentDBLogger(job_id=job_id, user_id=user_id)
