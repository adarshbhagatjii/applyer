"""
Graph package.

LangGraph workflow for job application automation.
"""

from .builder import (
    build_application_graph,
    get_application_graph,
    shutdown_graph,
)
from .state import ApplicationState, create_initial_state, get_final_email

__all__ = [
    # State
    "ApplicationState",
    "create_initial_state",
    "get_final_email",
    # Builder
    "build_application_graph",
    "get_application_graph",
    "shutdown_graph",
]
