"""
Approval Node - Human-in-the-loop approval with LangGraph interrupt.
"""

from langgraph.types import interrupt

from app.config import settings
from app.graph.state import ApplicationState, get_corrected_draft
from app.utils.logging import graph_logger


async def approval_node(state: ApplicationState) -> ApplicationState:
    """
    Pause workflow for human approval (LangGraph interrupt).
    
    This node uses LangGraph's interrupt() to pause execution
    and wait for user input via the API's approval endpoint.
    
    The user can:
    - Approve: Proceed to sending
    - Edit: Modify subject/body and proceed
    - Reject: Stop workflow
    
    Args:
        state: Current application state.
        
    Returns:
        Updated state after user approval/rejection.
    """
    graph_logger.info("Requesting human approval")
    
    state["current_stage"] = "awaiting_approval"
    state["awaiting_approval"] = True
    
    # Check if we should auto-send (DANGEROUS - disabled by default)
    if settings.auto_send and not state.get("free_llm"):
        graph_logger.warning(
            "AUTO_SEND is enabled - skipping human approval (NOT RECOMMENDED)"
        )
        state["approval_status"] = "auto_approved"
        state["awaiting_approval"] = False
        state["next_stage"] = "sending"
        return state
    
    # Pause execution and wait for user input
    # The user will interact via POST /apply/{thread_id}/approve
    # LangGraph will resume from here when the user responds
    
    final_draft = get_corrected_draft(state) or state.get("draft_email")
    evaluation = state.get("evaluation")
    evaluation_score = (
        evaluation.get("overall_score")
        if isinstance(evaluation, dict)
        else getattr(evaluation, "overall_score", None)
    )
    evaluation_verdict = (
        evaluation.get("verdict")
        if isinstance(evaluation, dict)
        else getattr(evaluation, "verdict", None)
    )

    approval_data = interrupt(
        {
            "message": "Email draft ready for review. Please approve, edit, or reject.",
            "draft_subject": getattr(final_draft, "subject", "")
                             or (final_draft.get("subject", "") if isinstance(final_draft, dict) else ""),
            "draft_body": getattr(final_draft, "body", "")
                          or (final_draft.get("body", "") if isinstance(final_draft, dict) else ""),
            "evaluation_score": evaluation_score,
            "evaluation_verdict": evaluation_verdict,
            "iteration_count": state.get("iteration_count", 0),
        }
    )
    
    # Execution resumes here after user provides approval decision
    # The approval_data will contain the user's response
    
    graph_logger.info(
        "Received approval response",
        action=approval_data.get("action") if approval_data else "unknown"
    )
    
    # Process approval response
    if not approval_data:
        # No approval data provided - this shouldn't happen
        state["errors"].append("No approval data received")
        state["should_stop"] = True
        state["stop_reason"] = "no_approval_data"
        state["current_stage"] = "failed"
        return state
    
    action = approval_data.get("action")
    state["approval_status"] = action
    state["awaiting_approval"] = False
    
    if action == "approve":
        # User approved - proceed to sending
        graph_logger.info("User approved email")
        state["next_stage"] = "sending"
    
    elif action == "edit":
        # User edited the draft
        edited_subject = approval_data.get("edited_subject")
        edited_body = approval_data.get("edited_body")
        
        if edited_subject:
            state["user_edited_subject"] = edited_subject
        if edited_body:
            state["user_edited_body"] = edited_body
        
        graph_logger.info(
            "User edited email",
            edited_subject=bool(edited_subject),
            edited_body=bool(edited_body)
        )
        
        # Proceed to sending with edited version
        state["next_stage"] = "sending"
    
    elif action == "reject":
        # User rejected - stop workflow
        feedback = approval_data.get("feedback", "No reason provided")
        state["approval_feedback"] = feedback
        
        graph_logger.info("User rejected email", feedback=feedback)
        
        state["should_stop"] = True
        state["stop_reason"] = "user_rejected"
        state["current_stage"] = "rejected"
    
    else:
        # Unknown action
        state["errors"].append(f"Unknown approval action: {action}")
        state["should_stop"] = True
        state["stop_reason"] = "invalid_approval_action"
        state["current_stage"] = "failed"
    
    return state
