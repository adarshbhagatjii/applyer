"""
Matcher Node - Match user profile to job requirements.
"""

from app.agents.matcher import matcher_agent
from app.graph.state import ApplicationState
from app.utils.logging import graph_logger


async def matcher_node(state: ApplicationState) -> ApplicationState:
    """
    Match user profile to job using the Matcher Agent.
    
    Analyzes skill overlap, experience relevance, and selects
    top achievements to highlight.
    
    Args:
        state: Current application state.
        
    Returns:
        Updated state with matching results.
    """
    graph_logger.info("Matching profile to job")
    
    state["current_stage"] = "matching"
    
    profile = state.get("user_profile")
    job_info = state.get("extracted_job")
    
    if not profile:
        state["errors"].append("No user profile available for matching")
        state["should_stop"] = True
        state["stop_reason"] = "no_profile"
        state["current_stage"] = "failed"
        return state
    
    if not job_info:
        state["errors"].append("No job information available for matching")
        state["should_stop"] = True
        state["stop_reason"] = "no_job_info"
        state["current_stage"] = "failed"
        return state
    
    try:
        # Run matching analysis
        matching = await matcher_agent.match(profile, job_info)
        
        state["matching_result"] = matching
        
        graph_logger.info(
            "Matching complete",
            match_score=matching.match_score,
            recommendation=matching.recommendation,
            matched_skills=len(matching.matched_skills),
            missing_skills=len(matching.missing_skills)
        )
        
        # Check if match is too poor
        if matching.recommendation == "poor_fit" and matching.match_score < 3.0:
            state["warnings"].append(
                f"Low match score ({matching.match_score}/10). "
                "Consider reviewing fit before proceeding."
            )
        
        # Proceed to generation
        state["next_stage"] = "generating"
    
    except Exception as e:
        graph_logger.error(f"Matcher node failed: {e}", exc_info=True)
        state["errors"].append(f"Matching error: {str(e)}")
        state["should_stop"] = True
        state["stop_reason"] = "matching_error"
        state["current_stage"] = "failed"
    
    return state
