"""
Generator Node - Generate tailored application email.
"""

from app.agents.generator import generator_agent
from app.graph.state import ApplicationState
from app.utils.logging import graph_logger


async def generator_node(state: ApplicationState) -> ApplicationState:
    """
    Generate application email using the Generator Agent.
    
    Creates personalized subject and body based on profile-job match.
    If this is an iteration, incorporates evaluator feedback.
    
    Args:
        state: Current application state.
        
    Returns:
        Updated state with email draft.
    """
    iteration = state.get("iteration_count", 0) + 1
    state["iteration_count"] = iteration
    
    graph_logger.info("Generating email", iteration=iteration)
    
    state["current_stage"] = "generating"
    
    profile = state.get("user_profile")
    job_info = state.get("extracted_job")
    matching = state.get("matching_result")
    
    if not all([profile, job_info, matching]):
        state["errors"].append("Missing data for email generation")
        state["should_stop"] = True
        state["stop_reason"] = "missing_generation_data"
        state["current_stage"] = "failed"
        return state
    
    try:
        # Get feedback if this is an iteration
        feedback = None
        if iteration > 1 and state.get("evaluation"):
            feedback = state["evaluation"].get_improvement_feedback()
            graph_logger.info(
                f"Iteration {iteration} with feedback",
                priority=state["evaluation"].iteration_priority
            )
        
        # Generate email
        draft = await generator_agent.generate(
            profile=profile,
            job_info=job_info,
            matching=matching,
            feedback=feedback,
            iteration=iteration
        )
        
        state["draft_email"] = draft
        
        graph_logger.info(
            "Email generated",
            iteration=iteration,
            subject_length=len(draft.subject),
            word_count=draft.word_count
        )
        
        # Proceed to correction
        state["next_stage"] = "correcting"
    
    except Exception as e:
        graph_logger.error(f"Generator node failed: {e}", exc_info=True)
        state["errors"].append(f"Generation error: {str(e)}")
        state["should_stop"] = True
        state["stop_reason"] = "generation_error"
        state["current_stage"] = "failed"
    
    return state
