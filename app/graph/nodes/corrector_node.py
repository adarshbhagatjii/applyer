"""
Corrector Node - Review and correct email draft.
"""

from app.agents.corrector import corrector_agent
from app.graph.state import ApplicationState
from app.utils.logging import graph_logger


async def corrector_node(state: ApplicationState) -> ApplicationState:
    """
    Correct email draft using the Corrector Agent.
    
    Identifies grammar, tone, hallucination, and instruction issues,
    then provides corrected version.
    
    Args:
        state: Current application state.
        
    Returns:
        Updated state with corrected email.
    """
    graph_logger.info("Correcting email draft")
    
    state["current_stage"] = "correcting"
    
    draft = state.get("draft_email")
    profile = state.get("user_profile")
    job_info = state.get("extracted_job")
    
    if not all([draft, profile, job_info]):
        state["errors"].append("Missing data for email correction")
        state["should_stop"] = True
        state["stop_reason"] = "missing_correction_data"
        state["current_stage"] = "failed"
        return state
    
    try:
        # Correct email
        corrected = await corrector_agent.correct(
            draft=draft,
            profile=profile,
            job_info=job_info
        )
        
        state["corrected_email"] = corrected
        
        # Log critical issues
        if corrected.critique.has_critical_issues():
            graph_logger.warning(
                "Critical issues found in email",
                hallucinations=len(corrected.critique.hallucination_warnings),
                missing_instructions=len(corrected.critique.missing_instructions)
            )
            
            state["warnings"].extend(corrected.critique.hallucination_warnings)
            state["warnings"].extend(corrected.critique.missing_instructions)
        
        graph_logger.info(
            "Correction complete",
            issues=corrected.critique.issue_count(),
            changes=len(corrected.changes_made),
            assessment=corrected.critique.overall_assessment
        )
        
        # Proceed to evaluation
        state["next_stage"] = "evaluating"
    
    except Exception as e:
        graph_logger.error(f"Corrector node failed: {e}", exc_info=True)
        state["errors"].append(f"Correction error: {str(e)}")
        state["should_stop"] = True
        state["stop_reason"] = "correction_error"
        state["current_stage"] = "failed"
    
    return state
