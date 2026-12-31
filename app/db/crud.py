"""
CRUD (Create, Read, Update, Delete) operations.

Database operations for profiles, applications, and email logs.
"""

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import func, select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    ApplicationModel,
    EmailLogModel,
    RateLimitModel,
    UserProfileModel,
)
from app.schemas.email import EmailSendResult
from app.schemas.evaluation import EmailEvaluation
from app.schemas.job_info import JobInfo
from app.schemas.profile import UserProfile


class ProfileEmailConflictError(ValueError):
    """Raised when a profile email belongs to a different authenticated user."""


# ===== User Profile Operations =====

async def create_or_update_profile(
    db: AsyncSession,
    profile: UserProfile,
    resume_path: Optional[str] = None,
    resume_filename: Optional[str] = None,
    user_id: Optional[int] = None,
) -> UserProfileModel:
    """
    Create or update user profile.
    
    Args:
        db: Database session.
        profile: User profile data.
        resume_path: Path to resume file.
        resume_filename: Original resume filename.
        
    Returns:
        Created or updated profile model.
    """
    # Deactivate only profiles belonging to this user.
    profile_query = select(UserProfileModel)
    if user_id is not None:
        profile_query = profile_query.where(UserProfileModel.user_id == user_id)
    all_profiles = (await db.execute(profile_query)).scalars().all()
    for profile_row in all_profiles:
        if user_id is None or getattr(profile_row, "user_id", None) == user_id:
            profile_row.is_active = False

    # Check if profile exists
    stmt = select(UserProfileModel).where(UserProfileModel.email == profile.email)
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()
    
    profile_data = profile.model_dump(mode="json")
    
    if existing:
        if existing.user_id not in (None, user_id):
            raise ProfileEmailConflictError(
                "This resume email is already associated with another account."
            )

        # Update existing
        existing.full_name = profile.full_name
        existing.phone = profile.phone
        existing.location = profile.location
        existing.profile_data = profile_data
        existing.updated_at = datetime.utcnow()
        existing.is_active = True
        if user_id is not None:
            existing.user_id = user_id
        
        if resume_path:
            existing.resume_file_path = resume_path
        if resume_filename:
            existing.resume_filename = resume_filename
        
        db.add(existing)
        return existing
    else:
        # Create new
        new_profile = UserProfileModel(
            full_name=profile.full_name,
            email=profile.email,
            phone=profile.phone,
            location=profile.location,
            profile_data=profile_data,
            resume_file_path=resume_path,
            resume_filename=resume_filename,
            is_active=True,
            user_id=user_id,
        )
        db.add(new_profile)
        return new_profile


async def get_profile_by_email(
    db: AsyncSession,
    email: str
) -> Optional[UserProfileModel]:
    """
    Get user profile by email.
    
    Args:
        db: Database session.
        email: User email.
        
    Returns:
        Profile model or None.
    """
    stmt = select(UserProfileModel).where(
        UserProfileModel.email == email,
        UserProfileModel.is_active == True
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_active_profile(
    db: AsyncSession,
    user_id: Optional[int] = None,
) -> Optional[UserProfileModel]:
    """
    Get the active user profile (assumes single user system).
    
    Args:
        db: Database session.
        
    Returns:
        Active profile or None.
    """
    stmt = select(UserProfileModel).where(UserProfileModel.is_active == True)
    if user_id is not None:
        stmt = stmt.where(UserProfileModel.user_id == user_id)
    stmt = stmt.order_by(UserProfileModel.updated_at.desc())
    result = await db.execute(stmt)
    return result.scalars().first()


# ===== Application Operations =====

async def create_application(
    db: AsyncSession,
    thread_id: str,
    user_email: str,
    job_info: JobInfo,
    user_id: Optional[int] = None,
) -> ApplicationModel:
    """
    Create a new application record.
    
    Args:
        db: Database session.
        thread_id: LangGraph thread ID.
        user_email: User email.
        job_info: Extracted job information.
        
    Returns:
        Created application model.
    """
    existing = await get_application_by_thread_id(db, thread_id, user_id=user_id)
    if existing is not None:
        return existing

    app = ApplicationModel(
        thread_id=thread_id,
        user_email=user_email,
        user_id=user_id,
        company=job_info.company,
        job_title=job_info.job_title,
        hr_email=job_info.get_primary_email() or "",
        job_location=job_info.location,
        job_code=job_info.job_code,
        job_info_data=job_info.model_dump(mode="json"),
        email_subject="",
        email_body="",
        status="started",
    )
    db.add(app)
    await db.flush()
    await db.flush()
    return app


async def get_application_by_thread_id(
    db: AsyncSession,
    thread_id: str,
    user_id: Optional[int] = None,
) -> Optional[ApplicationModel]:
    """
    Get application by thread ID.
    
    Args:
        db: Database session.
        thread_id: LangGraph thread ID.
        
    Returns:
        Application model or None.
    """
    stmt = select(ApplicationModel).where(ApplicationModel.thread_id == thread_id)
    if user_id is not None:
        stmt = stmt.where(ApplicationModel.user_id == user_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def update_application_status(
    db: AsyncSession,
    thread_id: str,
    status: str,
    user_id: Optional[int] = None,
) -> None:
    """
    Update application status.
    
    Args:
        db: Database session.
        thread_id: Thread ID.
        status: New status.
    """
    app = await get_application_by_thread_id(db, thread_id, user_id=user_id)
    if app:
        app.status = status
        app.updated_at = datetime.utcnow()
        db.add(app)


async def update_application_email(
    db: AsyncSession,
    thread_id: str,
    subject: str,
    body: str,
    cover_letter: Optional[str] = None,
    user_id: Optional[int] = None,
) -> None:
    """
    Update application email content.
    
    Args:
        db: Database session.
        thread_id: Thread ID.
        subject: Email subject.
        body: Email body.
        cover_letter: Optional cover letter.
    """
    app = await get_application_by_thread_id(db, thread_id, user_id=user_id)
    if app:
        app.email_subject = subject
        app.email_body = body
        if cover_letter:
            app.cover_letter = cover_letter
        app.updated_at = datetime.utcnow()
        db.add(app)


async def update_application_evaluation(
    db: AsyncSession,
    thread_id: str,
    evaluation: EmailEvaluation,
    iteration_count: int,
    user_id: Optional[int] = None,
) -> None:
    """
    Update application evaluation.
    
    Args:
        db: Database session.
        thread_id: Thread ID.
        evaluation: Evaluation result.
        iteration_count: Current iteration count.
    """
    app = await get_application_by_thread_id(db, thread_id, user_id=user_id)
    if app:
        app.overall_score = evaluation.overall_score
        app.evaluation_data = evaluation.model_dump(mode="json")
        app.iteration_count = iteration_count
        app.updated_at = datetime.utcnow()
        db.add(app)


async def update_application_send_result(
    db: AsyncSession,
    thread_id: str,
    send_result: EmailSendResult,
    user_id: Optional[int] = None,
) -> None:
    """
    Update application with send result.
    
    Args:
        db: Database session.
        thread_id: Thread ID.
        send_result: Send operation result.
    """
    app = await get_application_by_thread_id(db, thread_id, user_id=user_id)
    if app:
        app.was_sent = send_result.success and not send_result.dry_run
        app.sent_at = send_result.sent_at if app.was_sent else None
        app.send_result_data = send_result.model_dump(mode="json")
        app.is_dry_run = send_result.dry_run
        app.status = (
            "failed"
            if not send_result.success
            else "dry_run_sent"
            if send_result.dry_run
            else "sent"
        )
        app.completed_at = datetime.utcnow()
        app.updated_at = datetime.utcnow()
        db.add(app)


async def update_application_approval(
    db: AsyncSession,
    thread_id: str,
    action: str,
    feedback: Optional[str] = None,
    user_id: Optional[int] = None,
) -> None:
    """
    Update application approval status.
    
    Args:
        db: Database session.
        thread_id: Thread ID.
        action: Approval action (approve/edit/reject).
        feedback: User feedback.
    """
    app = await get_application_by_thread_id(db, thread_id, user_id=user_id)
    if app:
        app.user_approved = (action == "approve")
        app.approval_action = action
        app.user_feedback = feedback
        app.updated_at = datetime.utcnow()
        db.add(app)


async def check_duplicate_application(
    db: AsyncSession,
    user_email: str,
    company: str,
    job_title: str,
    hr_email: str,
    user_id: Optional[int] = None,
) -> bool:
    """
    Check if user already applied to this job.
    
    Args:
        db: Database session.
        user_email: User email.
        company: Company name.
        job_title: Job title.
        hr_email: HR email.
        
    Returns:
        True if duplicate exists.
    """
    stmt = select(ApplicationModel).where(
        and_(
            ApplicationModel.user_email == user_email,
            ApplicationModel.company == company,
            ApplicationModel.job_title == job_title,
            ApplicationModel.hr_email == hr_email,
            ApplicationModel.is_dry_run.is_(False),
        )
    )
    if user_id is not None:
        stmt = stmt.where(ApplicationModel.user_id == user_id)
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()
    return existing is not None


async def get_applications(
    db: AsyncSession,
    user_email: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
    user_id: Optional[int] = None,
) -> list[ApplicationModel]:
    """
    Get applications with optional filters.
    
    Args:
        db: Database session.
        user_email: Filter by user email.
        status: Filter by status.
        limit: Max results.
        offset: Offset for pagination.
        
    Returns:
        List of application models.
    """
    stmt = select(ApplicationModel)
    if user_id is not None:
        stmt = stmt.where(ApplicationModel.user_id == user_id)
    
    if user_email:
        stmt = stmt.where(ApplicationModel.user_email == user_email)
    if status:
        stmt = stmt.where(ApplicationModel.status == status)
    
    stmt = stmt.order_by(ApplicationModel.created_at.desc())
    stmt = stmt.limit(limit).offset(offset)
    
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_applications_count(
    db: AsyncSession,
    user_email: Optional[str] = None,
    status: Optional[str] = None,
    user_id: Optional[int] = None,
) -> int:
    """
    Get total count of applications.
    
    Args:
        db: Database session.
        user_email: Filter by user email.
        status: Filter by status.
        
    Returns:
        Total count.
    """
    stmt = select(func.count(ApplicationModel.id))
    if user_id is not None:
        stmt = stmt.where(ApplicationModel.user_id == user_id)
    
    if user_email:
        stmt = stmt.where(ApplicationModel.user_email == user_email)
    if status:
        stmt = stmt.where(ApplicationModel.status == status)
    
    result = await db.execute(stmt)
    return result.scalar_one()


# ===== Email Log Operations =====

async def create_email_log(
    db: AsyncSession,
    application_id: Optional[int],
    thread_id: Optional[str],
    from_email: str,
    to_email: str,
    subject: str,
    success: bool,
    message_id: Optional[str] = None,
    error_message: Optional[str] = None,
    is_dry_run: bool = True,
    retry_count: int = 0,
    send_method: str = "smtp",
) -> EmailLogModel:
    """
    Create email log entry.
    
    Args:
        db: Database session.
        (various email log fields)
        
    Returns:
        Created log model.
    """
    log = EmailLogModel(
        application_id=application_id,
        thread_id=thread_id,
        from_email=from_email,
        to_email=to_email,
        subject=subject,
        success=success,
        message_id=message_id,
        error_message=error_message,
        is_dry_run=is_dry_run,
        retry_count=retry_count,
        send_method=send_method,
    )
    db.add(log)
    return log


# ===== Rate Limiting Operations =====

async def get_or_create_rate_limit(
    db: AsyncSession,
    user_email: str,
    date: datetime,
) -> RateLimitModel:
    """
    Get or create rate limit record for user and date.
    
    Args:
        db: Database session.
        user_email: User email.
        date: Date (truncated to day).
        
    Returns:
        Rate limit model.
    """
    # Truncate to date only
    date_only = date.replace(hour=0, minute=0, second=0, microsecond=0)
    
    stmt = select(RateLimitModel).where(
        and_(
            RateLimitModel.user_email == user_email,
            RateLimitModel.date == date_only,
        )
    )
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()
    
    if existing:
        return existing
    else:
        new_limit = RateLimitModel(
            user_email=user_email,
            date=date_only,
            email_count=0,
        )
        db.add(new_limit)
        await db.flush()
        return new_limit


async def increment_rate_limit(
    db: AsyncSession,
    user_email: str,
) -> int:
    """
    Increment rate limit counter for today.
    
    Args:
        db: Database session.
        user_email: User email.
        
    Returns:
        New email count.
    """
    today = datetime.utcnow()
    rate_limit = await get_or_create_rate_limit(db, user_email, today)
    rate_limit.email_count += 1
    db.add(rate_limit)
    return rate_limit.email_count


async def check_rate_limit(
    db: AsyncSession,
    user_email: str,
    max_per_day: int,
) -> tuple[bool, int]:
    """
    Check if user is within rate limit.
    
    Args:
        db: Database session.
        user_email: User email.
        max_per_day: Maximum emails per day.
        
    Returns:
        Tuple of (allowed, current_count).
    """
    today = datetime.utcnow()
    rate_limit = await get_or_create_rate_limit(db, user_email, today)
    
    allowed = rate_limit.email_count < max_per_day
    return allowed, rate_limit.email_count
