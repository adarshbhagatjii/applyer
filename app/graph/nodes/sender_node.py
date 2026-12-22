"""
Sender Node - Send the approved email.
"""

from datetime import datetime

from app.config import settings
from app.db.crud import check_rate_limit, create_email_log, increment_rate_limit
from app.db.session import get_session_factory
from app.graph.state import ApplicationState, get_final_email
from app.schemas.email import EmailAttachment, EmailToSend
from app.tools.email_sender import send_email_direct
from app.utils.logging import graph_logger


async def sender_node(state: ApplicationState) -> ApplicationState:
    """
    Send the approved email.
    
    Performs final checks:
    - Rate limiting
    - Final email construction
    - Attachment preparation
    
    Then sends via email sender tool.
    
    Args:
        state: Current application state.
        
    Returns:
        Updated state with send result.
    """
    graph_logger.info("Preparing to send email")
    
    state["current_stage"] = "sending"
    
    # Get final email (user-edited or corrected)
    final_email = get_final_email(state)
    
    if not final_email:
        state["errors"].append("No final email available to send")
        state["should_stop"] = True
        state["stop_reason"] = "no_final_email"
        state["current_stage"] = "failed"
        return state
    
    job_info = state.get("extracted_job")
    profile = state.get("user_profile")
    
    if not all([job_info, profile]):
        state["errors"].append("Missing job info or profile for sending")
        state["should_stop"] = True
        state["stop_reason"] = "missing_send_data"
        state["current_stage"] = "failed"
        return state
    
    try:
        # Check rate limiting
        if not settings.dry_run:
            session_factory = get_session_factory()
            async with session_factory() as db:
                allowed, current_count = await check_rate_limit(
                    db=db,
                    user_email=profile.email,
                    max_per_day=settings.max_emails_per_day
                )
                
                if not allowed:
                    error_msg = (
                        f"Rate limit exceeded: {current_count}/{settings.max_emails_per_day} "
                        f"emails sent today"
                    )
                    state["errors"].append(error_msg)
                    state["should_stop"] = True
                    state["stop_reason"] = "rate_limit_exceeded"
                    state["current_stage"] = "failed"
                    
                    graph_logger.warning("Rate limit exceeded", count=current_count)
                    return state
        
        # Prepare attachments
        attachments = []
        if profile.resume_file_path:
            from pathlib import Path
            resume_path = Path(profile.resume_file_path)
            if resume_path.exists():
                attachments.append(
                    EmailAttachment(
                        filename=resume_path.name,
                        file_path=str(resume_path),
                        content_type="application/pdf",
                        size_bytes=resume_path.stat().st_size
                    )
                )
        
        # Construct email to send
        email_to_send = EmailToSend(
            to_email=job_info.get_primary_email(),
            to_name=None,  # Could extract from job posting
            subject=final_email.subject,
            body=final_email.body,
            body_format="plain",
            attachments=attachments,
        )
        
        graph_logger.info(
            "Sending email",
            to=email_to_send.to_email,
            subject=email_to_send.subject[:50],
            attachments=len(attachments),
            dry_run=settings.dry_run
        )
        
        # Send email
        send_result = await send_email_direct(email_to_send)
        
        state["send_result"] = send_result
        
        # Log to database
        try:
            session_factory = get_session_factory()
            async with session_factory() as db:
                await create_email_log(
                    db=db,
                    application_id=None,  # Will be set by logger node
                    thread_id=state.get("thread_id"),
                    from_email=settings.from_email,
                    to_email=email_to_send.to_email,
                    subject=email_to_send.subject,
                    success=send_result.success,
                    message_id=send_result.message_id,
                    error_message=send_result.error_message,
                    is_dry_run=send_result.dry_run,
                    retry_count=send_result.retry_count,
                    send_method="gmail_api" if settings.use_gmail_api else "smtp"
                )
                
                # Increment rate limit counter if actually sent
                if send_result.success and not send_result.dry_run:
                    await increment_rate_limit(db, profile.email)
                
                await db.commit()
        
        except Exception as e:
            graph_logger.warning(f"Failed to log email send: {e}")
            state["warnings"].append(f"Email log failed: {e}")
        
        # Check result
        if send_result.success:
            graph_logger.info(
                "Email sent successfully",
                message_id=send_result.message_id,
                dry_run=send_result.dry_run
            )
            state["next_stage"] = "logging"
        else:
            graph_logger.error(
                "Email send failed",
                error=send_result.error_message
            )
            state["errors"].append(f"Send failed: {send_result.error_message}")
            state["should_stop"] = True
            state["stop_reason"] = "send_failed"
            state["current_stage"] = "failed"
    
    except Exception as e:
        graph_logger.error(f"Sender node failed: {e}", exc_info=True)
        state["errors"].append(f"Send error: {str(e)}")
        state["should_stop"] = True
        state["stop_reason"] = "send_error"
        state["current_stage"] = "failed"
    
    return state
