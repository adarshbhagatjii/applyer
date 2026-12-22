"""
LangGraph workflow builder.

Constructs the application workflow StateGraph with checkpointing.
"""

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import StateGraph, END

from app.config import settings
from app.graph.edges import (
    route_after_approval,
    route_after_corrector,
    route_after_evaluator,
    route_after_free_mode,
    route_after_free_validation,
    route_after_generator,
    route_after_matcher,
    route_after_validation,
)
from app.graph.nodes.approval_node import approval_node
from app.graph.nodes.corrector_node import corrector_node
from app.graph.nodes.evaluator_node import evaluator_node
from app.graph.nodes.extractor_node import extractor_node
from app.graph.nodes.free_mode_node import free_mode_node
from app.graph.nodes.generator_node import generator_node
from app.graph.nodes.input_router import input_router_node
from app.graph.nodes.logger_node import logger_node
from app.graph.nodes.matcher_node import matcher_node
from app.graph.nodes.sender_node import sender_node
from app.graph.nodes.validator_node import validator_node
from app.graph.state import ApplicationState
from app.utils.logging import graph_logger


def error_handler_node(state: ApplicationState) -> ApplicationState:
    """
    Handle errors and end workflow gracefully.
    
    Args:
        state: Current state.
        
    Returns:
        State marked as failed.
    """
    graph_logger.error(
        "Workflow error handler",
        errors=state.get("errors", []),
        stop_reason=state.get("stop_reason")
    )
    
    if state.get("current_stage") != "failed":
        state["current_stage"] = "failed"
    
    return state


def complete_node(state: ApplicationState) -> ApplicationState:
    """
    Complete the workflow.
    
    Args:
        state: Current state.
        
    Returns:
        State marked as completed or failed.
    """
    from datetime import datetime
    
    if state.get("errors") and state.get("current_stage") != "rejected":
        state["current_stage"] = "failed"
    elif state.get("current_stage") not in [
        "completed",
        "rejected",
        "failed",
        "not_recommended",
    ]:
        state["current_stage"] = "completed"
    
    state["workflow_completed_at"] = datetime.utcnow().isoformat()
    
    graph_logger.info(
        f"Workflow {state['current_stage']}",
        errors=len(state.get("errors", [])),
        warnings=len(state.get("warnings", []))
    )
    
    return state


async def build_application_graph():
    """
    Build the job application LangGraph workflow.
    
    Returns:
        Compiled StateGraph with checkpointing.
    """
    graph_logger.info("Building application graph")
    
    # Create graph
    workflow = StateGraph(ApplicationState)
    
    # Add nodes
    workflow.add_node("input_router", input_router_node)
    workflow.add_node("extractor_node", extractor_node)
    workflow.add_node("validator_node", validator_node)
    workflow.add_node("approval_node", approval_node)
    workflow.add_node("sender_node", sender_node)
    workflow.add_node("logger_node", logger_node)
    workflow.add_node("error_handler", error_handler_node)
    workflow.add_node("complete", complete_node)
    
    # Set entry point
    workflow.set_entry_point("input_router")
    
    # Add edges
    # input_router -> extractor_node
    workflow.add_edge("input_router", "extractor_node")
    
    # extractor_node -> validator_node
    workflow.add_edge("extractor_node", "validator_node")
    
    if settings.free_llm:
        workflow.add_node("free_mode_node", free_mode_node)
        workflow.add_conditional_edges(
            "validator_node",
            route_after_free_validation,
            {
                "free_mode_node": "free_mode_node",
                "error_handler": "error_handler",
            },
        )
        workflow.add_conditional_edges(
            "free_mode_node",
            route_after_free_mode,
            {
                "approval_node": "approval_node",
                "complete": "complete",
                "error_handler": "error_handler",
            },
        )
    else:
        workflow.add_node("matcher_node", matcher_node)
        workflow.add_node("generator_node", generator_node)
        workflow.add_node("corrector_node", corrector_node)
        workflow.add_node("evaluator_node", evaluator_node)

        # validator_node -> matcher_node or error_handler (conditional)
        workflow.add_conditional_edges(
            "validator_node",
            route_after_validation,
            {
                "matcher_node": "matcher_node",
                "error_handler": "error_handler"
            }
        )

        # matcher -> generator or error
        workflow.add_conditional_edges(
            "matcher_node",
            route_after_matcher,
            {"generator_node": "generator_node", "error_handler": "error_handler"},
        )

        # generator -> corrector or error
        workflow.add_conditional_edges(
            "generator_node",
            route_after_generator,
            {"corrector_node": "corrector_node", "error_handler": "error_handler"},
        )

        # corrector -> evaluator or error
        workflow.add_conditional_edges(
            "corrector_node",
            route_after_corrector,
            {"evaluator_node": "evaluator_node", "error_handler": "error_handler"},
        )

        # evaluator_node -> generator_node (iterate) or approval_node (conditional)
        workflow.add_conditional_edges(
            "evaluator_node",
            route_after_evaluator,
            {
                "generator_node": "generator_node",
                "approval_node": "approval_node",
                "error_handler": "error_handler",
            }
        )
    
    # approval_node -> sender_node or complete (conditional)
    workflow.add_conditional_edges(
        "approval_node",
        route_after_approval,
        {
            "sender_node": "sender_node",
            "complete": "complete"
        }
    )
    
    # sender_node -> logger_node
    workflow.add_edge("sender_node", "logger_node")
    
    # logger_node -> END
    workflow.add_edge("logger_node", END)
    
    # error_handler -> complete
    workflow.add_edge("error_handler", "complete")
    
    # complete -> END
    workflow.add_edge("complete", END)
    
    # Create checkpointer (SQLite-based persistence)
    global _checkpointer_context
    _checkpointer_context = AsyncSqliteSaver.from_conn_string(
        settings.langgraph_checkpoint_db
    )
    checkpointer = await _checkpointer_context.__aenter__()
    
    # Initialize checkpointer
    await checkpointer.setup()
    
    # Compile graph with checkpointing
    app = workflow.compile(checkpointer=checkpointer)
    
    graph_logger.info("Application graph built successfully")
    
    return app


# Global graph instance (will be initialized on startup)
_app_graph = None
_checkpointer_context = None


async def get_application_graph():
    """
    Get or create the global application graph instance.
    
    Returns:
        Compiled LangGraph application.
    """
    global _app_graph, _checkpointer_context
    
    if _app_graph is None:
        _app_graph = await build_application_graph()
    
    return _app_graph


async def shutdown_graph():
    """
    Shutdown graph and cleanup resources.
    """
    global _app_graph, _checkpointer_context
    
    if _app_graph is not None:
        graph_logger.info("Shutting down application graph")
        _app_graph = None

    if _checkpointer_context is not None:
        await _checkpointer_context.__aexit__(None, None, None)
        _checkpointer_context = None
