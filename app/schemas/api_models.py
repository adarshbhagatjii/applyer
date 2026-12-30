"""
API request and response models.

Pydantic models for FastAPI endpoints.
"""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field

from .email import EmailDraft, CoverLetter, EmailSendResult
from .evaluation import EmailEvaluation
from .job_info import JobInfo
from .profile import UserProfile


# ===== Profile Endpoints =====

class ResumeUploadResponse(BaseModel):
    """Response after resume upload."""
    
    success: bool = Field(..., description="Upload success status")
    profile_id: Optional[str] = Field(default=None, description="Profile ID")
    parsed_profile: Optional[UserProfile] = Field(
        default=None,
        description="Parsed profile data"
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Parse warnings"
    )
    message: str = Field(default="", description="Result message")


class ProfileResponse(BaseModel):
    """Response for profile retrieval."""
    
    profile: UserProfile = Field(..., description="User profile")
    last_updated: Optional[datetime] = Field(
        default=None,
        description="Last update timestamp"
    )


# ===== Application Endpoints =====

class ApplyTextRequest(BaseModel):
    """Request to apply with text job posting."""
    
    text: str = Field(
        ...,
        description="Job posting text",
        min_length=20
    )
    user_notes: Optional[str] = Field(
        default=None,
        description="Optional notes from user (custom instructions)"
    )
    share_to_explore: bool = Field(
        default=True,
        description="Share extracted public job details in Explore"
    )


class ApplyImageRequest(BaseModel):
    """Metadata for image-based application (file is multipart upload)."""
    
    user_notes: Optional[str] = Field(
        default=None,
        description="Optional notes from user"
    )


class ApplicationStartResponse(BaseModel):
    """Response when application workflow starts."""
    
    thread_id: str = Field(..., description="LangGraph thread ID for this application")
    status: str = Field(default="started", description="Workflow status")
    extracted_job: Optional[JobInfo] = Field(
        default=None,
        description="Extracted job information (if extraction completed)"
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Warnings or non-critical issues"
    )
    needs_manual_review: bool = Field(
        default=False,
        description="Whether the draft must be manually reviewed before use",
    )
    message: str = Field(default="", description="Status message")


class ApplicationStatusResponse(BaseModel):
    """Response for application status check."""
    
    thread_id: str = Field(..., description="Thread ID")
    status: str = Field(
        ...,
        description="Workflow status, including 'not_recommended' and 'awaiting_approval'",
    )
    
    # Data at current stage
    job_info: Optional[JobInfo] = Field(default=None, description="Extracted job info")
    draft_email: Optional[EmailDraft] = Field(default=None, description="Current draft")
    cover_letter: Optional[CoverLetter] = Field(
        default=None,
        description="Cover letter if generated"
    )
    evaluation: Optional[EmailEvaluation] = Field(
        default=None,
        description="Latest evaluation"
    )
    
    # Iteration info
    iteration_count: int = Field(default=0, description="Number of correction iterations")
    max_iterations: int = Field(default=3, description="Max allowed iterations")
    
    # Approval state
    awaiting_approval: bool = Field(
        default=False,
        description="Whether waiting for user approval"
    )
    can_approve: bool = Field(
        default=False,
        description="Whether draft is ready for approval"
    )
    sender_email: Optional[EmailStr] = Field(
        default=None,
        description="Connected Gmail address used for live sending",
    )
    effective_dry_run: bool = Field(
        default=True,
        description="Whether this user's approval will produce a dry run",
    )
    live_send_allowed: bool = Field(
        default=False,
        description="Whether the server permits live sending",
    )
    needs_manual_review: bool = Field(
        default=False,
        description="Whether this draft must be manually reviewed before use",
    )
    
    # Results
    send_result: Optional[EmailSendResult] = Field(
        default=None,
        description="Send result if completed"
    )
    
    errors: list[str] = Field(default_factory=list, description="Errors encountered")
    warnings: list[str] = Field(default_factory=list, description="Workflow warnings")
    
    created_at: Optional[datetime] = Field(
        default=None,
        description="When workflow started"
    )
    updated_at: Optional[datetime] = Field(
        default=None,
        description="Last state update"
    )


class ApprovalAction(BaseModel):
    """User approval action."""
    
    action: Literal["approve", "edit", "reject"] = Field(
        ...,
        description="Approval decision"
    )
    
    # For 'edit' action
    edited_subject: Optional[str] = Field(
        default=None,
        description="Edited subject line (if action=edit)"
    )
    edited_body: Optional[str] = Field(
        default=None,
        description="Edited email body (if action=edit)"
    )
    
    # Optional feedback
    feedback: Optional[str] = Field(
        default=None,
        description="User feedback or reason for rejection"
    )


class ApprovalResponse(BaseModel):
    """Response after approval action."""
    
    thread_id: str = Field(..., description="Thread ID")
    action_taken: str = Field(..., description="Action that was processed")
    status: str = Field(..., description="New workflow status")
    message: str = Field(default="", description="Result message")
    
    # If approved and sent
    send_result: Optional[EmailSendResult] = Field(
        default=None,
        description="Send result if email was sent"
    )


# ===== Application History =====

class ApplicationHistoryItem(BaseModel):
    """Single application history entry."""
    
    id: int = Field(..., description="Application ID")
    thread_id: str = Field(..., description="LangGraph thread ID")
    
    company: str = Field(..., description="Company name")
    job_title: str = Field(..., description="Job title")
    hr_email: EmailStr = Field(..., description="HR email")
    
    status: str = Field(..., description="Final status")
    overall_score: Optional[float] = Field(
        default=None,
        description="Evaluation score"
    )
    
    was_sent: bool = Field(default=False, description="Whether email was sent")
    sent_at: Optional[datetime] = Field(default=None, description="Send timestamp")
    
    created_at: datetime = Field(..., description="Application created timestamp")


class ApplicationHistoryResponse(BaseModel):
    """Response for application history list."""
    
    applications: list[ApplicationHistoryItem] = Field(
        default_factory=list,
        description="List of applications"
    )
    total: int = Field(default=0, description="Total count")
    page: int = Field(default=1, description="Current page")
    page_size: int = Field(default=20, description="Items per page")


class ApplicationDetailResponse(BaseModel):
    """Detailed view of a single application."""
    
    id: int = Field(..., description="Application ID")
    thread_id: str = Field(..., description="Thread ID")
    
    job_info: JobInfo = Field(..., description="Job information")
    final_email: EmailDraft = Field(..., description="Final email draft")
    cover_letter: Optional[CoverLetter] = Field(
        default=None,
        description="Cover letter if generated"
    )
    evaluation: Optional[EmailEvaluation] = Field(
        default=None,
        description="Final evaluation"
    )
    
    status: str = Field(..., description="Application status")
    iteration_count: int = Field(default=0, description="Number of iterations")
    
    was_sent: bool = Field(default=False, description="Whether sent")
    send_result: Optional[EmailSendResult] = Field(
        default=None,
        description="Send result"
    )
    
    created_at: datetime = Field(..., description="Created timestamp")
    updated_at: datetime = Field(..., description="Updated timestamp")


# ===== Health Check =====

class HealthResponse(BaseModel):
    """Health check response."""
    
    status: str = Field(default="ok", description="Service status")
    version: str = Field(..., description="Application version")
    llm_provider: str = Field(..., description="Configured LLM provider")
    database_connected: bool = Field(..., description="Database connection status")
    timestamp: datetime = Field(..., description="Current server time")
