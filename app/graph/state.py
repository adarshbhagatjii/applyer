"""
LangGraph application state definition.

TypedDict representing the complete state of a job application workflow.
"""

from typing import Optional, TypedDict

from app.schemas.email import (
    CorrectedEmail,
    CoverLetter,
    EmailDraft,
    EmailSendResult,
    MatchingResult,
)
from app.schemas.evaluation import EmailEvaluation
from app.schemas.job_info import JobInfo
from app.schemas.profile import UserProfile


class ApplicationState(TypedDict, total=False):
    """
    Complete state for job application workflow.
    
    This state is passed through all nodes in the LangGraph.
    Fields are updated progressively as the workflow executes.
    """
    
    # ===== Input =====
    raw_text: Optional[str]
    """Job posting text (if text input)"""
    
    image_bytes: Optional[bytes]
    """Image data (if image input)"""
    
    image_format: Optional[str]
    """Image format: png, jpg, jpeg, webp"""
    
    input_type: Optional[str]
    """Type of input: 'text' or 'image'"""
    
    user_notes: Optional[str]
    """Optional user notes or custom instructions"""
    
    # ===== Extraction Stage =====
    extracted_job: Optional[JobInfo]
    """Extracted job information"""

    skip_extraction: bool
    """Whether an existing job record should bypass extraction"""
    
    extraction_warnings: list[str]
    """Non-critical extraction warnings"""
    
    # ===== Validation Stage =====
    validation_passed: bool
    """Whether validation checks passed"""
    
    validation_errors: list[str]
    """Validation error messages"""
    
    is_duplicate: bool
    """Whether this is a duplicate application"""
    
    # ===== User Profile =====
    user_profile: Optional[UserProfile]
    """User's profile and resume data"""
    
    # ===== Matching Stage =====
    matching_result: Optional[MatchingResult]
    """Profile-job matching analysis"""
    
    # ===== Generation Stage =====
    draft_email: Optional[EmailDraft]
    """Current email draft"""

    needs_manual_review: bool
    """Whether the draft must be manually reviewed before use"""

    free_recommendation: Optional[str]
    """Free-mode apply recommendation"""

    free_cache_key: Optional[str]
    """Durable free-mode cache key for resuming completed steps"""
    
    draft_cover_letter: Optional[CoverLetter]
    """Optional cover letter"""
    
    # ===== Correction Stage =====
    corrected_email: Optional[CorrectedEmail]
    """Corrected email with critique"""
    
    # ===== Evaluation Stage =====
    evaluation: Optional[EmailEvaluation]
    """Email evaluation scores and verdict"""
    
    evaluation_history: list[EmailEvaluation]
    """History of evaluations across iterations"""
    
    # ===== Iteration Control =====
    iteration_count: int
    """Current iteration number"""
    
    max_iterations: int
    """Maximum allowed iterations"""
    
    should_iterate: bool
    """Whether to loop back for improvement"""
    
    # ===== Approval Stage =====
    awaiting_approval: bool
    """Whether workflow is paused for human approval"""
    
    approval_status: Optional[str]
    """Approval decision: 'approved', 'edited', 'rejected'"""
    
    approval_feedback: Optional[str]
    """User feedback on the draft"""
    
    # If user edits the draft
    user_edited_subject: Optional[str]
    """User's edited subject line"""
    
    user_edited_body: Optional[str]
    """User's edited email body"""
    
    # ===== Sending Stage =====
    send_result: Optional[EmailSendResult]
    """Result of email send operation"""
    
    # ===== Workflow Control =====
    current_stage: str
    """Current stage: routing, extracting, validating, matching, generating, correcting, evaluating, awaiting_approval, sending, logging, completed, failed"""
    
    next_stage: Optional[str]
    """Next stage to execute (for routing)"""
    
    # ===== Error Handling =====
    errors: list[str]
    """List of errors encountered"""
    
    warnings: list[str]
    """List of non-critical warnings"""
    
    should_stop: bool
    """Whether workflow should stop immediately"""
    
    stop_reason: Optional[str]
    """Reason for stopping"""
    
    # ===== Metadata =====
    thread_id: Optional[str]
    """LangGraph thread ID"""

    user_id: Optional[int]
    """Authenticated user ID"""

    free_llm: bool
    """Per-user workflow mode; contains no credentials."""

    rapid_ocr: bool
    """Whether per-user RapidOCR is enabled."""
    
    workflow_started_at: Optional[str]
    """ISO timestamp when workflow started"""
    
    workflow_completed_at: Optional[str]
    """ISO timestamp when workflow completed"""


def create_initial_state(
    text: Optional[str] = None,
    image_bytes: Optional[bytes] = None,
    image_format: str = "png",
    user_notes: Optional[str] = None,
    max_iterations: int = 3
) -> ApplicationState:
    """
    Create initial application state.
    
    Args:
        text: Job posting text.
        image_bytes: Image data.
        image_format: Image format.
        user_notes: User notes.
        max_iterations: Max correction iterations.
        
    Returns:
        Initial state dict.
    """
    from datetime import datetime
    
    return ApplicationState(
        # Input
        raw_text=text,
        image_bytes=image_bytes,
        image_format=image_format,
        input_type="text" if text else "image",
        user_notes=user_notes,
        
        # Extraction
        extracted_job=None,
        skip_extraction=False,
        extraction_warnings=[],
        
        # Validation
        validation_passed=False,
        validation_errors=[],
        is_duplicate=False,
        
        # Profile
        user_profile=None,
        
        # Matching
        matching_result=None,
        
        # Generation
        draft_email=None,
        draft_cover_letter=None,
        needs_manual_review=False,
        free_recommendation=None,
        free_cache_key=None,
        
        # Correction
        corrected_email=None,
        
        # Evaluation
        evaluation=None,
        evaluation_history=[],
        
        # Iteration
        iteration_count=0,
        max_iterations=max_iterations,
        should_iterate=False,
        
        # Approval
        awaiting_approval=False,
        approval_status=None,
        approval_feedback=None,
        user_edited_subject=None,
        user_edited_body=None,
        
        # Sending
        send_result=None,
        
        # Workflow
        current_stage="routing",
        next_stage=None,
        
        # Errors
        errors=[],
        warnings=[],
        should_stop=False,
        stop_reason=None,
        
        # Metadata
        thread_id=None,
        user_id=None,
        free_llm=False,
        rapid_ocr=False,
        workflow_started_at=datetime.utcnow().isoformat(),
        workflow_completed_at=None,
    )


def get_final_email(state: ApplicationState) -> Optional[EmailDraft]:
    """
    Get the final email to send (user-edited or corrected or original).
    
    Args:
        state: Application state.
        
    Returns:
        Final email draft or None.
    """
    # If user edited, use their version
    if state.get("user_edited_subject") or state.get("user_edited_body"):
        # Create modified draft
        base = get_corrected_draft(state) or state.get("draft_email")
        if base:
            subject = getattr(base, "subject", None)
            body = getattr(base, "body", None)
            return EmailDraft(
                subject=state.get("user_edited_subject") or subject or "",
                body=state.get("user_edited_body") or body or "",
                tone=getattr(base, "tone", "professional"),
                personalization_elements=getattr(base, "personalization_elements", []) or [],
                highlighted_skills=getattr(base, "highlighted_skills", []) or [],
                includes_instructions=getattr(base, "includes_instructions", False),
                word_count=len((state.get("user_edited_body") or body or "").split())
            )
    
    # Otherwise use corrected version
    corrected_draft = get_corrected_draft(state)
    if corrected_draft:
        return corrected_draft
    
    # Fallback to original draft
    return state.get("draft_email")


def get_corrected_draft(state: ApplicationState) -> Optional[EmailDraft]:
    """Get a corrected draft whether the state contains a model or dictionary."""
    corrected = state.get("corrected_email")
    if corrected is None:
        return None

    if isinstance(corrected, dict):
        draft = corrected.get("corrected_draft")
        if isinstance(draft, dict):
            return EmailDraft.model_validate(draft)
        return draft

    return getattr(corrected, "corrected_draft", None)
