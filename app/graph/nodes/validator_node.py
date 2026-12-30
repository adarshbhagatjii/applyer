"""
Validator Node - Validate email addresses and check for duplicates.
"""

from app.config import settings
from app.db.crud import check_duplicate_application
from app.db.session import get_session_factory
from app.graph.state import ApplicationState
from app.tools.email_validator import email_validator
from app.utils.logging import graph_logger


async def validator_node(state: ApplicationState) -> ApplicationState:
    """
    Validate extracted job information.
    
    Checks:
    - Email format and domain validity
    - MX records (if enabled)
    - Duplicate applications
    - Required fields present
    
    Args:
        state: Current application state.
        
    Returns:
        Updated state with validation results.
    """
    graph_logger.info("Validating job information")
    
    state["current_stage"] = "validating"
    state["validation_passed"] = False
    state["validation_errors"] = []
    
    job_info = state.get("extracted_job")
    
    if not job_info:
        state["validation_errors"].append("No job information to validate")
        state["should_stop"] = True
        state["stop_reason"] = "no_job_info"
        state["current_stage"] = "failed"
        return state
    
    # Check required fields
    if not job_info.job_title:
        state["validation_errors"].append("Job title is missing")
    
    if not job_info.company:
        state["validation_errors"].append("Company name is missing")
    
    if not job_info.job_description:
        state["validation_errors"].append("Job description is missing")
    
    # Check email
    if not job_info.hr_emails or len(job_info.hr_emails) == 0:
        state["validation_errors"].append(
            "No HR email found - cannot send application without recipient"
        )
    else:
        # Validate email format and domain
        primary_email = job_info.get_primary_email()
        
        if settings.enable_email_validation:
            validation_result = email_validator.validate_full(primary_email)
            
            if not validation_result["valid"]:
                errors = validation_result.get("errors", [])
                state["validation_errors"].append(
                    f"Email validation failed: {'; '.join(errors)}"
                )
            else:
                graph_logger.info(f"Email validated: {primary_email}")
    
    # Check for duplicates (if enabled and we have required fields)
    if settings.enable_duplicate_check and state.get("user_profile"):
        try:
            session_factory = get_session_factory()
            async with session_factory() as db:
                is_duplicate = await check_duplicate_application(
                    db=db,
                    user_email=state["user_profile"].email,
                    company=job_info.company,
                    job_title=job_info.job_title,
                    hr_email=job_info.get_primary_email() or "",
                    user_id=state.get("user_id"),
                )
                
                if is_duplicate:
                    state["is_duplicate"] = True
                    state["validation_errors"].append(
                        f"Duplicate application: already applied to {job_info.company} "
                        f"for {job_info.job_title}"
                    )
                    graph_logger.warning(
                        "Duplicate application detected",
                        company=job_info.company,
                        title=job_info.job_title
                    )
        
        except Exception as e:
            graph_logger.warning(f"Duplicate check failed: {e}")
            state["warnings"].append(f"Could not check for duplicates: {e}")
    
    # Determine validation result
    if len(state["validation_errors"]) == 0:
        state["validation_passed"] = True
        state["next_stage"] = "matching"
        graph_logger.info("Validation passed")
    else:
        state["validation_passed"] = False
        state["should_stop"] = True
        state["stop_reason"] = "validation_failed"
        state["current_stage"] = "failed"
        
        graph_logger.error(
            "Validation failed",
            error_count=len(state["validation_errors"])
        )
    
    return state
