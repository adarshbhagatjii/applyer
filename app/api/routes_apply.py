"""
Job application workflow routes.
"""

import uuid
import hashlib
import json
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from langgraph.types import Command
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_active_profile, get_application_by_thread_id, get_db
from app.auth import get_current_user
from app.db.models import GmailAccountModel, UserModel, UserProfileModel
from app.db.shared_jobs import save_shared_job
from app.db.session import get_session_factory
from app.graph import create_initial_state, get_application_graph
from app.graph.state import ApplicationState
from app.config import settings
from app.schemas.api_models import (
    ApplicationStartResponse,
    ApplicationStatusResponse,
    ApplyTextRequest,
    ApprovalAction,
    ApprovalResponse,
)
from app.schemas.job_info import JobInfo
from app.schemas.profile import UserProfile
from app.utils.free_mode_cache import free_mode_cache, make_free_mode_cache_key
from app.utils.logging import api_logger
from app.utils.llm_usage import start_llm_usage_tracking, stop_llm_usage_tracking
from app.services.user_settings import (
    current_runtime_config,
    get_user_runtime_config,
    use_runtime_config,
)

router = APIRouter(prefix="/apply", tags=["Application"])


def _cached_start_response(
    entry: dict[str, Any],
    *,
    status: str,
    message: str,
) -> ApplicationStartResponse:
    job = entry.get("extracted_job")
    return ApplicationStartResponse(
        thread_id=entry["thread_id"],
        status=status,
        extracted_job=JobInfo.model_validate(job) if job else None,
        message=message,
    )


async def _try_share_job(
    user: UserModel,
    profile_model: UserProfileModel,
    response: ApplicationStartResponse,
    share_to_explore: bool,
) -> None:
    if not share_to_explore or response.extracted_job is None:
        return
    private_values = tuple(
        value
        for value in (
            user.name,
            user.email,
            profile_model.full_name,
            profile_model.email,
            profile_model.phone,
        )
        if value
    )
    try:
        async with get_session_factory()() as share_db:
            try:
                shared_job = await save_shared_job(
                    share_db,
                    user=user,
                    job=response.extracted_job,
                    private_values=private_values,
                )
                await share_db.commit()
                if shared_job is not None:
                    api_logger.info("Job shared in Explore", shared_job_id=shared_job.id)
            except Exception:
                await share_db.rollback()
                raise
    except Exception:
        api_logger.exception("Failed to share extracted job in Explore")


async def _start_workflow(
    initial_state: ApplicationState,
    profile_model: UserProfileModel,
    user: UserModel,
) -> ApplicationStartResponse:
    """Run one graph request, with durable single-flight caching in free mode."""
    thread_id = str(uuid.uuid4())
    cache_key = None
    runtime = current_runtime_config()

    if runtime.free_llm:
        profile_version = hashlib.sha256(
            json.dumps(
                {
                    "updated_at": profile_model.updated_at.isoformat(),
                    "profile": profile_model.profile_data,
                },
                sort_keys=True,
                separators=(",", ":"),
                default=str,
            ).encode("utf-8")
        ).hexdigest()
        cache_key = make_free_mode_cache_key(
            user_id=user.id,
            input_type=initial_state["input_type"],
            raw_text=initial_state.get("raw_text"),
            image_bytes=initial_state.get("image_bytes"),
            profile_version=profile_version,
            provider=runtime.provider,
            model_name=runtime.model_name,
            temperature=runtime.temperature,
        )
        claim = await free_mode_cache.claim(cache_key, thread_id)
        if not claim["claimed"]:
            api_logger.info(
                "Application LLM usage",
                thread_id=claim["thread_id"],
                mode="free",
                llm_calls=0,
                input_tokens=0,
                output_tokens=0,
                total_tokens=0,
                cache_hit=bool(claim.get("cache_hit")),
            )
            if claim.get("cache_hit"):
                return ApplicationStartResponse.model_validate(claim["response"])
            if claim.get("duplicate"):
                api_logger.info(
                    "Duplicate free-mode application request",
                    thread_id=claim["thread_id"],
                    cache_hit=False,
                )
                return _cached_start_response(
                    claim,
                    status="running",
                    message="An identical application request is already running.",
                )
            if claim.get("rate_limited"):
                return _cached_start_response(
                    claim,
                    status="failed",
                    message=claim.get("error_message")
                    or "The Groq rate limit is active; wait before retrying.",
                )
        thread_id = claim["thread_id"]
        initial_state["free_cache_key"] = cache_key

    initial_state["thread_id"] = thread_id
    initial_state["user_id"] = user.id
    initial_state["user_profile"] = UserProfile(**profile_model.profile_data)
    usage, usage_token = start_llm_usage_tracking()
    mode = "free" if runtime.free_llm else "standard"

    try:
        application_graph = await get_application_graph()
        config = {"configurable": {"thread_id": thread_id}}
        final_state = await application_graph.ainvoke(initial_state, config)
        status = final_state.get("current_stage", "started")
        errors = final_state.get("errors", [])
        message = (
            "; ".join(errors)
            if runtime.free_llm and status == "failed" and errors
            else "Application workflow started"
        )
        response_data: dict[str, Any] = {
            "thread_id": thread_id,
            "status": status,
            "extracted_job": final_state.get("extracted_job"),
            "warnings": final_state.get("warnings", []),
            "message": message,
        }
        if runtime.free_llm:
            response_data["needs_manual_review"] = final_state.get(
                "needs_manual_review",
                False,
            )
        response = ApplicationStartResponse(
            **response_data,
        )

        if cache_key:
            if status == "failed":
                await free_mode_cache.fail(
                    cache_key,
                    message,
                    retry_after_seconds=usage.retry_after_seconds,
                )
            else:
                await free_mode_cache.complete(
                    cache_key,
                    response.model_dump(mode="json"),
                )
        return response
    except Exception as error:
        if cache_key:
            await free_mode_cache.fail(
                cache_key,
                str(error),
                retry_after_seconds=usage.retry_after_seconds,
            )
        raise
    finally:
        api_logger.info(
            "Application LLM usage",
            thread_id=thread_id,
            mode=mode,
            llm_calls=usage.calls,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            total_tokens=usage.total_tokens,
        )
        stop_llm_usage_tracking(usage_token)


async def start_user_workflow(
    initial_state: ApplicationState,
    profile_model: UserProfileModel,
    user: UserModel,
    db: AsyncSession,
    request_api_key: Optional[str] = None,
) -> ApplicationStartResponse:
    """Run a workflow with authenticated, request-scoped settings and credentials."""
    runtime = await get_user_runtime_config(db, user.id, request_api_key)
    if runtime.provider != "groq" and not runtime.model_name:
        raise HTTPException(
            status_code=409,
            detail=f"Set a model name for {runtime.provider} in Settings first.",
        )
    if runtime.provider != "groq" and not runtime.api_key:
        raise HTTPException(
            status_code=409,
            detail=f"Add an API key for {runtime.provider} in Settings first.",
        )
    if (
        initial_state.get("input_type") == "image"
        and not runtime.rapid_ocr
        and not runtime.vision_model_name
    ):
        raise HTTPException(
            status_code=409,
            detail="Set a vision model or enable RapidOCR in Settings before image applications.",
        )
    initial_state["free_llm"] = runtime.free_llm
    initial_state["rapid_ocr"] = runtime.rapid_ocr
    with use_runtime_config(runtime):
        return await _start_workflow(initial_state, profile_model, user)


@router.post(
    "/text",
    response_model=ApplicationStartResponse,
    response_model_exclude_unset=True,
)
async def apply_with_text(
    request: ApplyTextRequest,
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
    request_api_key: Optional[str] = Header(default=None, alias="X-LLM-API-Key"),
) -> ApplicationStartResponse:
    """
    Start job application workflow with text input.
    
    Initiates the LangGraph workflow with job posting text.
    
    Args:
        request: Job posting text and optional notes.
        db: Database session.
        
    Returns:
        Thread ID and initial extraction results.
    """
    api_logger.info("Starting application with text", length=len(request.text))
    
    # Check for profile
    profile_model = await get_active_profile(db, user_id=user.id)
    if not profile_model:
        raise HTTPException(
            status_code=400,
            detail="No profile found. Please upload a resume first."
        )
    
    try:
        initial_state = create_initial_state(
            text=request.text,
            user_notes=request.user_notes
        )
        response = await start_user_workflow(
            initial_state, profile_model, user, db, request_api_key
        )
        await _try_share_job(user, profile_model, response, request.share_to_explore)
        return response
    
    except Exception as e:
        api_logger.error(f"Failed to start workflow: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start application workflow: {str(e)}"
        )


@router.post(
    "/image",
    response_model=ApplicationStartResponse,
    response_model_exclude_unset=True,
)
async def apply_with_image(
    file: UploadFile = File(...),
    user_notes: Optional[str] = Form(None),
    share_to_explore: bool = Form(True),
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
    request_api_key: Optional[str] = Header(default=None, alias="X-LLM-API-Key"),
) -> ApplicationStartResponse:
    """
    Start job application workflow with image input.
    
    Initiates the LangGraph workflow with job posting screenshot.
    
    Args:
        file: Job posting image (png, jpg, jpeg, webp).
        user_notes: Optional user notes.
        db: Database session.
        
    Returns:
        Thread ID and initial extraction results.
    """
    api_logger.info("Starting application with image", filename=file.filename)
    
    # Check for profile
    profile_model = await get_active_profile(db, user_id=user.id)
    if not profile_model:
        raise HTTPException(
            status_code=400,
            detail="No profile found. Please upload a resume first."
        )
    
    # Validate image format
    allowed_formats = ["png", "jpg", "jpeg", "webp"]
    file_ext = file.filename.split(".")[-1].lower()
    
    if file_ext not in allowed_formats:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported image format: {file_ext}. Allowed: {', '.join(allowed_formats)}"
        )
    
    try:
        # Read image
        image_bytes = await file.read()
        
        initial_state = create_initial_state(
            image_bytes=image_bytes,
            image_format=file_ext,
            user_notes=user_notes
        )
        response = await start_user_workflow(
            initial_state, profile_model, user, db, request_api_key
        )
        await _try_share_job(user, profile_model, response, share_to_explore)
        return response
    
    except Exception as e:
        api_logger.error(f"Failed to start workflow with image: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start application workflow: {str(e)}"
        )


@router.get(
    "/{thread_id}",
    response_model=ApplicationStatusResponse,
    response_model_exclude_unset=True,
)
async def get_application_status(
    thread_id: str,
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
) -> ApplicationStatusResponse:
    """
    Get application workflow status.
    
    Returns current state including draft email, evaluation, etc.
    
    Args:
        thread_id: LangGraph thread ID.
        db: Database session.
        
    Returns:
        Current workflow state.
    """
    api_logger.info("Getting application status", thread_id=thread_id)
    
    try:
        db_application = await get_application_by_thread_id(
            db, thread_id, user_id=user.id
        )
        if db_application is not None and getattr(db_application, "user_id", None) not in (None, user.id):
            raise HTTPException(status_code=404, detail="Application not found")
        # Get graph
        app = await get_application_graph()
        
        # Get state from checkpointer
        config = {"configurable": {"thread_id": thread_id}}
        
        # Get current state
        state_snapshot = await app.aget_state(config)
        
        if not state_snapshot or not state_snapshot.values:
            raise HTTPException(
                status_code=404,
                detail=f"Application not found: {thread_id}"
            )
        
        state = state_snapshot.values
        if state.get("user_id") != user.id:
            raise HTTPException(status_code=404, detail="Application not found")
        runtime = await get_user_runtime_config(db, user.id, load_api_key=False)
        
        # Get final email only when it is safe to present it.
        from app.graph.state import get_final_email
        
        # Build response
        final_draft = None
        if (
            state.get("current_stage") != "failed"
            or state.get("stop_reason") == "gmail_reconnect_required"
        ):
            final_draft = get_final_email(state)

        response_data: dict[str, Any] = {
            "thread_id": thread_id,
            "status": state.get("current_stage", "unknown"),
            "job_info": state.get("extracted_job"),
            "draft_email": final_draft,
            "cover_letter": state.get("draft_cover_letter"),
            "evaluation": state.get("evaluation"),
            "iteration_count": state.get("iteration_count", 0),
            "max_iterations": state.get("max_iterations", 3),
            "awaiting_approval": state.get("awaiting_approval", False),
            "can_approve": (
                state.get("current_stage") == "awaiting_approval"
                or state.get("stop_reason") == "gmail_reconnect_required"
            ),
            "sender_email": await _get_sender_email(db, user.id),
            "send_result": state.get("send_result"),
            "errors": state.get("errors", []),
            "created_at": state.get("workflow_started_at"),
            "updated_at": state.get("workflow_completed_at"),
            "effective_dry_run": runtime.effective_dry_run,
            "live_send_allowed": settings.allow_live_send,
        }
        if state.get("free_llm"):
            response_data["needs_manual_review"] = state.get(
                "needs_manual_review",
                False,
            )
            response_data["warnings"] = state.get("warnings", [])

        return ApplicationStatusResponse(
            **response_data,
        )
    
    except HTTPException:
        raise
    except Exception as e:
        api_logger.error(f"Failed to get status: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get application status: {str(e)}"
        )


@router.post("/{thread_id}/approve", response_model=ApprovalResponse)
async def approve_application(
    thread_id: str,
    action: ApprovalAction,
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
) -> ApprovalResponse:
    """
    Approve, edit, or reject application email.
    
    Resumes the LangGraph workflow from the approval interrupt.
    
    Args:
        thread_id: LangGraph thread ID.
        action: Approval decision (approve/edit/reject).
        db: Database session.
        
    Returns:
        Result of approval action.
    """
    api_logger.info(
        "Processing approval",
        thread_id=thread_id,
        action=action.action
    )
    
    try:
        db_application = await get_application_by_thread_id(
            db, thread_id, user_id=user.id
        )
        if db_application is not None and getattr(db_application, "user_id", None) not in (None, user.id):
            raise HTTPException(status_code=404, detail="Application not found")
        # Get graph
        app = await get_application_graph()
        
        # Check current state
        config = {"configurable": {"thread_id": thread_id}}
        state_snapshot = await app.aget_state(config)
        
        if not state_snapshot or not state_snapshot.values:
            raise HTTPException(
                status_code=404,
                detail=f"Application not found: {thread_id}"
            )
        
        state = state_snapshot.values
        if state.get("user_id") != user.id:
            raise HTTPException(status_code=404, detail="Application not found")
        runtime = await get_user_runtime_config(db, user.id, load_api_key=False)
        
        retryable_gmail_failure = (
            state.get("current_stage") == "failed"
            and state.get("stop_reason") == "gmail_reconnect_required"
        )
        if not state.get("awaiting_approval") and not retryable_gmail_failure:
            raise HTTPException(
                status_code=400,
                detail="Application is not awaiting approval"
            )
        
        if action.action in {"approve", "edit"} and not runtime.effective_dry_run:
            account_result = await db.execute(
                select(GmailAccountModel).where(GmailAccountModel.user_id == user.id)
            )
            if account_result.scalar_one_or_none() is None:
                raise HTTPException(
                    status_code=409,
                    detail="Connect or reconnect Gmail before approving a live email.",
                )

        if retryable_gmail_failure:
            from app.graph.nodes.sender_node import sender_node

            retry_state = dict(state)
            retry_state["errors"] = [
                error
                for error in retry_state.get("errors", [])
                if error != "Reconnect Gmail to send this application."
            ]
            retry_state["send_result"] = None
            retry_state["should_stop"] = False
            retry_state["stop_reason"] = None
            retry_state["current_stage"] = "sending"
            retry_state["approval_status"] = action.action
            if action.action == "edit":
                retry_state["user_edited_subject"] = action.edited_subject
                retry_state["user_edited_body"] = action.edited_body
            with use_runtime_config(runtime):
                retry_state = await sender_node(retry_state)
                await app.aupdate_state(config, retry_state, as_node="sender_node")
                final_state = await app.ainvoke(None, config)
            send_result = final_state.get("send_result")
            send_succeeded = (
                send_result.get("success", False)
                if isinstance(send_result, dict)
                else bool(send_result and send_result.success)
            )
            return ApprovalResponse(
                thread_id=thread_id,
                action_taken=action.action,
                status=final_state.get("current_stage", "unknown"),
                message=(
                    "Application email sent."
                    if send_succeeded
                    else "Gmail send failed. Reconnect Gmail and retry."
                ),
                send_result=send_result,
            )

        # Resume workflow with approval data
        # LangGraph will resume from the interrupt() call in approval_node
        approval_data = {
            "action": action.action,
            "edited_subject": action.edited_subject,
            "edited_body": action.edited_body,
            "feedback": action.feedback
        }
        
        # Update graph with approval response
        with use_runtime_config(runtime):
            final_state = await app.ainvoke(
                Command(resume=approval_data),
                config,
            )
        
        api_logger.info(
            "Approval processed",
            thread_id=thread_id,
            action=action.action,
            final_stage=final_state.get("current_stage")
        )
        
        # Return result
        send_result = final_state.get("send_result")
        send_succeeded = (
            send_result.get("success", False)
            if isinstance(send_result, dict)
            else bool(send_result and send_result.success)
        )
        message = f"Application {action.action}d successfully"
        if action.action in {"approve", "edit"} and send_result and not send_succeeded:
            message = (
                send_result.get("error_message")
                if isinstance(send_result, dict)
                else send_result.error_message
            ) or "Gmail could not send this email. Please reconnect Gmail and retry."

        return ApprovalResponse(
            thread_id=thread_id,
            action_taken=action.action,
            status=final_state.get("current_stage", "unknown"),
            message=message,
            send_result=send_result,
        )
    
    except HTTPException:
        raise
    except Exception as e:
        api_logger.error(f"Approval failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process approval: {str(e)}"
        )


async def _get_sender_email(db: AsyncSession, user_id: int) -> Optional[str]:
    result = await db.execute(
        select(GmailAccountModel.email).where(GmailAccountModel.user_id == user_id)
    )
    return result.scalar_one_or_none()


@router.get("", response_model=list)
async def get_application_history(
    status: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
):
    """
    Get application history.
    
    Returns list of past applications with optional status filter.
    
    Args:
        status: Filter by status (optional).
        limit: Max results (default 20).
        offset: Offset for pagination.
        db: Database session.
        
    Returns:
        List of application history items.
    """
    api_logger.info("Getting application history", status=status, limit=limit)
    
    try:
        from app.db import get_applications
        
        applications = await get_applications(
            db=db,
            user_id=user.id,
            status=status,
            limit=limit,
            offset=offset
        )
        
        # Convert to response models
        from app.schemas.api_models import ApplicationHistoryItem
        
        items = [
            ApplicationHistoryItem(
                id=app.id,
                thread_id=app.thread_id,
                company=app.company,
                job_title=app.job_title,
                hr_email=app.hr_email,
                status=app.status,
                overall_score=app.overall_score,
                was_sent=app.was_sent,
                sent_at=app.sent_at,
                created_at=app.created_at
            )
            for app in applications
        ]
        
        return items
    
    except Exception as e:
        api_logger.error(f"Failed to get history: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get application history: {str(e)}"
        )
