"""
Job application workflow routes.
"""

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from langgraph.types import Command
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_active_profile, get_application_by_thread_id, get_db
from app.graph import create_initial_state, get_application_graph
from app.schemas.api_models import (
    ApplicationStartResponse,
    ApplicationStatusResponse,
    ApplyTextRequest,
    ApprovalAction,
    ApprovalResponse,
)
from app.utils.logging import api_logger

router = APIRouter(prefix="/apply", tags=["Application"])


@router.post("/text", response_model=ApplicationStartResponse)
async def apply_with_text(
    request: ApplyTextRequest,
    db: AsyncSession = Depends(get_db)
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
    profile_model = await get_active_profile(db)
    if not profile_model:
        raise HTTPException(
            status_code=400,
            detail="No profile found. Please upload a resume first."
        )
    
    try:
        # Create initial state
        thread_id = str(uuid.uuid4())
        initial_state = create_initial_state(
            text=request.text,
            user_notes=request.user_notes
        )
        initial_state["thread_id"] = thread_id
        
        # Get user profile
        from app.schemas.profile import UserProfile
        initial_state["user_profile"] = UserProfile(**profile_model.profile_data)
        
        # Get graph
        app = await get_application_graph()
        
        # Start workflow (run async)
        config = {"configurable": {"thread_id": thread_id}}
        
        # Invoke graph asynchronously
        # This will run until it hits the approval interrupt
        final_state = await app.ainvoke(initial_state, config)
        
        api_logger.info(
            "Workflow started",
            thread_id=thread_id,
            stage=final_state.get("current_stage")
        )
        
        # Return initial response
        return ApplicationStartResponse(
            thread_id=thread_id,
            status=final_state.get("current_stage", "started"),
            extracted_job=final_state.get("extracted_job"),
            warnings=final_state.get("warnings", []),
            message="Application workflow started"
        )
    
    except Exception as e:
        api_logger.error(f"Failed to start workflow: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start application workflow: {str(e)}"
        )


@router.post("/image", response_model=ApplicationStartResponse)
async def apply_with_image(
    file: UploadFile = File(...),
    user_notes: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db)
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
    profile_model = await get_active_profile(db)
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
        
        # Create initial state
        thread_id = str(uuid.uuid4())
        initial_state = create_initial_state(
            image_bytes=image_bytes,
            image_format=file_ext,
            user_notes=user_notes
        )
        initial_state["thread_id"] = thread_id
        
        # Get user profile
        from app.schemas.profile import UserProfile
        initial_state["user_profile"] = UserProfile(**profile_model.profile_data)
        
        # Get graph
        app = await get_application_graph()
        
        # Start workflow
        config = {"configurable": {"thread_id": thread_id}}
        final_state = await app.ainvoke(initial_state, config)
        
        api_logger.info(
            "Workflow started with image",
            thread_id=thread_id,
            stage=final_state.get("current_stage")
        )
        
        return ApplicationStartResponse(
            thread_id=thread_id,
            status=final_state.get("current_stage", "started"),
            extracted_job=final_state.get("extracted_job"),
            warnings=final_state.get("warnings", []),
            message="Application workflow started with image"
        )
    
    except Exception as e:
        api_logger.error(f"Failed to start workflow with image: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start application workflow: {str(e)}"
        )


@router.get("/{thread_id}", response_model=ApplicationStatusResponse)
async def get_application_status(
    thread_id: str,
    db: AsyncSession = Depends(get_db)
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
        
        # Get final email only when it is safe to present it.
        from app.graph.state import get_final_email
        
        # Build response
        final_draft = None
        if state.get("current_stage") != "failed":
            final_draft = get_final_email(state)

        return ApplicationStatusResponse(
            thread_id=thread_id,
            status=state.get("current_stage", "unknown"),
            job_info=state.get("extracted_job"),
            draft_email=final_draft,
            cover_letter=state.get("draft_cover_letter"),
            evaluation=state.get("evaluation"),
            iteration_count=state.get("iteration_count", 0),
            max_iterations=state.get("max_iterations", 3),
            awaiting_approval=state.get("awaiting_approval", False),
            can_approve=state.get("current_stage") == "awaiting_approval",
            send_result=state.get("send_result"),
            errors=state.get("errors", []),
            created_at=state.get("workflow_started_at"),
            updated_at=state.get("workflow_completed_at")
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
    db: AsyncSession = Depends(get_db)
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
        
        # Verify it's awaiting approval
        if not state.get("awaiting_approval"):
            raise HTTPException(
                status_code=400,
                detail="Application is not awaiting approval"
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
        return ApprovalResponse(
            thread_id=thread_id,
            action_taken=action.action,
            status=final_state.get("current_stage", "unknown"),
            message=f"Application {action.action}d successfully",
            send_result=final_state.get("send_result")
        )
    
    except HTTPException:
        raise
    except Exception as e:
        api_logger.error(f"Approval failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process approval: {str(e)}"
        )


@router.get("", response_model=list)
async def get_application_history(
    status: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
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
        
        # Get active profile
        profile_model = await get_active_profile(db)
        user_email = profile_model.email if profile_model else None
        
        applications = await get_applications(
            db=db,
            user_email=user_email,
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
