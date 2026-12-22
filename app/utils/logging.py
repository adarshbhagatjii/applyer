"""
Logging configuration.

Provides structured logging for the application.
"""

import logging
import sys
from pathlib import Path
from typing import Any

from app.config import settings


def setup_logging() -> None:
    """
    Configure application-wide logging.
    
    Sets up console and optionally file logging with appropriate formatting.
    """
    # Create logs directory if it doesn't exist
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    
    # Set level from settings
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    root_logger.setLevel(log_level)
    
    # Remove existing handlers
    root_logger.handlers = []
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    
    # Format
    formatter = logging.Formatter(
        fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler (if not in debug mode)
    if not settings.debug:
        file_handler = logging.FileHandler(log_dir / "applyer.log")
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    # Suppress noisy third-party loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a module.
    
    Args:
        name: Logger name (typically __name__).
        
    Returns:
        Configured logger instance.
    """
    return StructuredLogger(name)


class StructuredLogger:
    """
    Wrapper for structured logging with additional context.
    
    Useful for adding request IDs, user context, etc. to logs.
    """
    
    def __init__(self, name: str, **default_context: Any):
        """
        Initialize structured logger.
        
        Args:
            name: Logger name.
            **default_context: Default context fields to include in all logs.
        """
        self.logger = logging.getLogger(name)
        self.default_context = default_context
    
    def _format_message(self, message: str, **context: Any) -> str:
        """Format message with context."""
        full_context = {**self.default_context, **context}
        
        if full_context:
            context_str = " | ".join(f"{k}={v}" for k, v in full_context.items())
            return f"{message} | {context_str}"
        return message
    
    def debug(self, message: str, **context: Any) -> None:
        """Log debug message."""
        self.logger.debug(self._format_message(message, **context))
    
    def info(self, message: str, **context: Any) -> None:
        """Log info message."""
        self.logger.info(self._format_message(message, **context))
    
    def warning(self, message: str, **context: Any) -> None:
        """Log warning message."""
        self.logger.warning(self._format_message(message, **context))
    
    def error(self, message: str, **context: Any) -> None:
        """Log error message."""
        self.logger.error(self._format_message(message, **context))
    
    def exception(self, message: str, **context: Any) -> None:
        """Log exception with traceback."""
        self.logger.exception(self._format_message(message, **context))


# Application-wide loggers
app_logger = get_logger("app")
graph_logger = get_logger("app.graph")
agent_logger = get_logger("app.agents")
tool_logger = get_logger("app.tools")
api_logger = get_logger("app.api")
