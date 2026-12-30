"""
Logger Node - Persist application to database.
"""

from datetime import datetime

from app.db.crud import (
    create_application,
    update_application_approval,
    update_application_email,
    update_application_evaluation,
    update_application_send_result,
    update_application_status,
)
from app.db.session import get_session_factory
from app.graph.state import ApplicationState, get_final_email
from app.schemas.email import EmailSendResult
from app.utils.logging import graph_logger


async def logger_node(state: ApplicationState) -> ApplicationState:
    """
    Log application to database.
    
    Creates or updates application record with final state.
    
    Args:
        state: Current application state.
        
    Returns:
        Updated state marked as completed.
    """
    graph_logger.info("Logging application to database")
    
    state["current_stage"] = "logging"
    
    job_info = state.get("extracted_job")
    profile = state.get("user_profile")
    final_email = get_final_email(state)
    
    if not all([job_info, profile, final_email]):
        graph_logger.warning("Missing data for database logging - skipping")
        state["warnings"].append("Application not logged to database (missing data)")
        state["current_stage"] = "completed"
        state["workflow_completed_at"] = datetime.utcnow().isoformat()
        return state
    
    try:
        session_factory = get_session_factory()
        async with session_factory() as db:
            # Create application record
            application = await create_application(
                db=db,
                thread_id=state.get("thread_id", ""),
                user_email=profile.email,
                job_info=job_info,
                user_id=state.get("user_id"),
            )
            
            # Update with email content
            cover_letter = state.get("draft_cover_letter")
            await update_application_email(
                db=db,
                thread_id=state["thread_id"],
                subject=final_email.subject,
                body=final_email.body,
                cover_letter=cover_letter.content if cover_letter else None,
                user_id=state.get("user_id"),
            )
            
            # Update with evaluation
            if state.get("evaluation"):
                await update_application_evaluation(
                    db=db,
                    thread_id=state["thread_id"],
                    evaluation=state["evaluation"],
                    iteration_count=state.get("iteration_count", 0),
                    user_id=state.get("user_id"),
                )
            
            # Update with approval status
            if state.get("approval_status"):
                await update_application_approval(
                    db=db,
                    thread_id=state["thread_id"],
                    action=state["approval_status"],
                    feedback=state.get("approval_feedback"),
                    user_id=state.get("user_id"),
                )
            
            # Update with send result
            if state.get("send_result"):
                await update_application_send_result(
                    db=db,
                    thread_id=state["thread_id"],
                    send_result=state["send_result"],
                    user_id=state.get("user_id"),
                )
            else:
                # Mark as completed even if not sent
                await update_application_status(
                    db=db,
                    thread_id=state["thread_id"],
                    status="completed",
                    user_id=state.get("user_id"),
                )
            
            await db.commit()
            
            graph_logger.info(
                "Application logged to database",
                application_id=application.id,
                company=job_info.company,
                title=job_info.job_title
            )
    
    except Exception as e:
        graph_logger.error(f"Database logging failed: {e}", exc_info=True)
        state["errors"].append(f"Database logging error: {str(e)}")
        state["warnings"].append("Application may not be fully logged to database")
    
    send_result = state.get("send_result")
    if isinstance(send_result, dict):
        send_result = EmailSendResult.model_validate(send_result)
        state["send_result"] = send_result
    if send_result and not send_result.success:
        state["current_stage"] = "failed"
    elif send_result and send_result.dry_run:
        state["current_stage"] = "dry_run_sent"
    elif send_result:
        state["current_stage"] = "sent"
    else:
        state["current_stage"] = "completed"
    state["workflow_completed_at"] = datetime.utcnow().isoformat()
    
    graph_logger.info("Workflow completed")
    
    return state
