"""
Structured Logging Configuration for Form Filler.

Provides:
- JSON-formatted logs for production
- Console logs for development
- Separate log files for jobs
- Context-aware logging with user_id, job_id, form_url
"""

import logging
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from contextvars import ContextVar

# Context variables for structured logging
current_job_id: ContextVar[Optional[str]] = ContextVar("job_id", default=None)
current_user_id: ContextVar[Optional[str]] = ContextVar("user_id", default=None)
current_form_url: ContextVar[Optional[str]] = ContextVar("form_url", default=None)


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging."""

    def format(self, record: logging.LogRecord) -> str:
        log_obj = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "job_id": current_job_id.get(),
            "user_id": current_user_id.get(),
            "form_url": current_form_url.get(),
        }

        # Add exception info if present
        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)

        # Add extra fields
        if hasattr(record, "extra_data"):
            log_obj.update(record.extra_data)

        return json.dumps(log_obj)


class ConsoleFormatter(logging.Formatter):
    """Colored console formatter for development."""

    COLORS = {
        "DEBUG": "\033[36m",    # Cyan
        "INFO": "\033[32m",     # Green
        "WARNING": "\033[33m",  # Yellow
        "ERROR": "\033[31m",    # Red
        "CRITICAL": "\033[35m", # Magenta
    }
    RESET = "\033[0m"

    def format(self, record: logging.LogRecord) -> str:
        color = self.COLORS.get(record.levelname, "")
        job_id = current_job_id.get()
        prefix = f"[{job_id[:8]}] " if job_id else ""
        return f"{color}{record.levelname:8}{self.RESET} {prefix}{record.getMessage()}"


def setup_logging(
    level: str = "INFO",
    log_dir: str = "data/logs",
    json_output: bool = True
) -> None:
    """
    Set up logging for the application.

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_dir: Directory for log files
        json_output: Whether to use JSON format (for production)
    """
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper()))

    # Clear existing handlers
    root_logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(ConsoleFormatter())
    root_logger.addHandler(console_handler)

    # File handler (JSON format)
    if json_output:
        file_handler = logging.FileHandler(
            log_path / f"form_filler_{datetime.now().strftime('%Y%m%d')}.jsonl"
        )
        file_handler.setFormatter(JSONFormatter())
        root_logger.addHandler(file_handler)

    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("chromadb").setLevel(logging.WARNING)


class JobLogger:
    """Context manager for job-specific logging."""

    def __init__(self, job_id: str, user_id: str, form_url: str):
        self.job_id = job_id
        self.user_id = user_id
        self.form_url = form_url
        self.tokens = []

    def __enter__(self):
        self.tokens = [
            current_job_id.set(self.job_id),
            current_user_id.set(self.user_id),
            current_form_url.set(self.form_url),
        ]
        return self

    def __exit__(self, *args):
        for token, var in zip(self.tokens, [current_job_id, current_user_id, current_form_url]):
            var.reset(token)

    def info(self, msg: str, **kwargs):
        logging.info(msg, extra={"extra_data": kwargs})

    def error(self, msg: str, **kwargs):
        logging.error(msg, extra={"extra_data": kwargs})

    def debug(self, msg: str, **kwargs):
        logging.debug(msg, extra={"extra_data": kwargs})

