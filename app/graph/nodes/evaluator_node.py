"""
Evaluator Node - Evaluate email draft quality.
"""

from app.agents.evaluator import evaluator_agent
from app.config import settings
from app.graph.state import ApplicationState
from app.utils.logging import graph_logger


async def evaluator_node(state: ApplicationState) -> ApplicationState:
    """
    Evaluate email draft using the Evaluator Agent.
    
    Scores across 6 dimensions and determines if another iteration
    is needed or if the email is ready for approval.
    
    Args:
        state: Current application state.
        
    Returns:
        Updated state with evaluation and iteration decision.
    """
    graph_logger.info("Evaluating email draft")
    
    state["current_stage"] = "evaluating"
    
    # Get the corrected email (or fallback to draft)
    corrected_email = state.get("corrected_email")
    if corrected_email:
        draft = corrected_email.corrected_draft
    else:
        draft = state.get("draft_email")
    
    profile = state.get("user_profile")
    job_info = state.get("extracted_job")
    
    if not all([draft, profile, job_info]):
        state["errors"].append("Missing data for email evaluation")
        state["should_stop"] = True
        state["stop_reason"] = "missing_evaluation_data"
        state["current_stage"] = "failed"
        return state
    
    try:
        # Evaluate email
        evaluation = await evaluator_agent.evaluate(
            draft=draft,
            profile=profile,
            job_info=job_info,
            threshold=settings.min_evaluation_score
        )
        
        state["evaluation"] = evaluation
        
        # Add to history
        if "evaluation_history" not in state:
            state["evaluation_history"] = []
        state["evaluation_history"].append(evaluation)
        
        graph_logger.info(
            "Evaluation complete",
            overall_score=evaluation.overall_score,
            verdict=evaluation.verdict,
            passed=evaluation.pass_threshold,
            iteration=state.get("iteration_count", 0)
        )
        
        # Determine next step
        iteration_count = state.get("iteration_count", 0)
        max_iterations = state.get("max_iterations", settings.max_correction_iterations)
        
        # Check if should iterate
        should_iterate = (
            evaluation.should_iterate
            and not evaluation.pass_threshold
            and iteration_count < max_iterations
        )
        
        state["should_iterate"] = should_iterate
        
        if should_iterate:
            # Loop back to generator with feedback
            graph_logger.info(
                f"Iterating (attempt {iteration_count + 1}/{max_iterations})",
                score=evaluation.overall_score,
                priority=evaluation.iteration_priority
            )
            state["next_stage"] = "generating"
        
        elif evaluation.pass_threshold:
            # Passed - proceed to approval
            graph_logger.info(
                "Email passed evaluation",
                score=evaluation.overall_score
            )
            state["current_stage"] = "awaiting_approval"
            state["awaiting_approval"] = True
            state["next_stage"] = "awaiting_approval"
        
        else:
            # Failed but max iterations reached - still go to approval
            # Let human decide
            graph_logger.warning(
                f"Max iterations reached ({max_iterations}) without passing threshold",
                score=evaluation.overall_score
            )
            state["warnings"].append(
                f"Email did not pass threshold ({evaluation.overall_score:.1f} < "
                f"{settings.min_evaluation_score}) after {max_iterations} iterations. "
                "Human review required."
            )
            state["current_stage"] = "awaiting_approval"
            state["awaiting_approval"] = True
            state["next_stage"] = "awaiting_approval"
    
    except Exception as e:
        graph_logger.error(f"Evaluator node failed: {e}", exc_info=True)
        state["errors"].append(f"Evaluation error: {str(e)}")
        state["should_stop"] = True
        state["stop_reason"] = "evaluation_error"
        state["current_stage"] = "failed"
    
    return state
