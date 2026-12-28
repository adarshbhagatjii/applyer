"""
Input Router Node - Route text vs image input.
"""

from app.graph.state import ApplicationState
from app.utils.logging import graph_logger


async def input_router_node(state: ApplicationState) -> ApplicationState:
    """
    Route input based on type (text or image).
    
    Determines the extraction method and sets next stage.
    
    Args:
        state: Current application state.
        
    Returns:
        Updated state with routing decision.
    """
    graph_logger.info("Routing input", input_type=state.get("input_type"))

    if state.get("skip_extraction") and state.get("extracted_job"):
        state["current_stage"] = "routing"
        state["next_stage"] = "validating"
        return state
    
    # Validate input
    has_text = bool(state.get("raw_text"))
    has_image = bool(state.get("image_bytes"))
    
    if not has_text and not has_image:
        state["errors"].append("No input provided - need text or image")
        state["should_stop"] = True
        state["stop_reason"] = "no_input"
        state["current_stage"] = "failed"
        return state
    
    # Set input type if not already set
    if not state.get("input_type"):
        state["input_type"] = "text" if has_text else "image"
    
    # Route to extraction
    state["current_stage"] = "routing"
    state["next_stage"] = "extracting"
    
    graph_logger.info(
        f"Routed to extraction via {state['input_type']}",
        has_text=has_text,
        has_image=has_image
    )
    
    return state
