"""
Conditional edges for LangGraph routing.

Determines which node to execute next based on state.
"""

from typing import Literal

from app.graph.state import ApplicationState
from app.utils.logging import graph_logger


def route_after_validation(
    state: ApplicationState
) -> Literal["matcher_node", "free_mode_node", "error_handler"]:
    """
    Route after validation node.
    
    Args:
        state: Current state.
        
    Returns:
        Next node name.
    """
    if state.get("should_stop"):
        return "error_handler"
    if state.get("validation_passed"):
        if state.get("free_llm"):
            return "free_mode_node"
        return "matcher_node"
    
    return "error_handler"


def route_after_free_validation(
    state: ApplicationState,
) -> Literal["free_mode_node", "error_handler"]:
    if state.get("should_stop"):
        return "error_handler"
    return "free_mode_node" if state.get("validation_passed") else "error_handler"


def route_after_evaluator(
    state: ApplicationState
) -> Literal["generator_node", "approval_node", "error_handler"]:
    """
    Route after evaluator node.
    
    If should_iterate is True, loop back to generator.
    Otherwise, proceed to approval.
    
    Args:
        state: Current state.
        
    Returns:
        Next node name.
    """
    if state.get("should_stop"):
        return "error_handler"
    if state.get("should_iterate"):
        graph_logger.info(
            "Routing back to generator for iteration",
            iteration=state.get("iteration_count", 0)
        )
        return "generator_node"
    else:
        graph_logger.info("Routing to approval")
        return "approval_node"


def route_after_approval(
    state: ApplicationState
) -> Literal["sender_node", "complete"]:
    """
    Route after approval node.
    
    If approved or edited, proceed to sender.
    If rejected or error, end.
    
    Args:
        state: Current state.
        
    Returns:
        Next node name or END.
    """
    if state.get("should_stop"):
        return "complete"

    approval_status = state.get("approval_status")

    if approval_status in ["approve", "edit", "auto_approved"]:
        return "sender_node"

    return "complete"


def route_after_matcher(
    state: ApplicationState
) -> Literal["generator_node", "error_handler"]:
    if state.get("should_stop"):
        return "error_handler"
    return "generator_node"


def route_after_free_mode(
    state: ApplicationState,
) -> Literal["approval_node", "complete", "error_handler"]:
    if state.get("should_stop") and state.get("current_stage") == "failed":
        return "error_handler"
    if state.get("free_recommendation") == "do_not_apply" or state.get("current_stage") == "not_recommended":
        return "complete"
    return "approval_node"


def route_after_generator(
    state: ApplicationState
) -> Literal["corrector_node", "error_handler"]:
    if state.get("should_stop"):
        return "error_handler"
    return "corrector_node"


def route_after_corrector(
    state: ApplicationState
) -> Literal["evaluator_node", "error_handler"]:
    if state.get("should_stop"):
        return "error_handler"
    return "evaluator_node"


def should_continue(state: ApplicationState) -> bool:
    """
    Determine if workflow should continue or stop.
    
    Args:
        state: Current state.
        
    Returns:
        True to continue, False to stop.
    """
    return not state.get("should_stop", False)
