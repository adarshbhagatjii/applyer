"""
SQLAlchemy database models.

Stores application history, user profiles, and email tracking.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Float,
    Integer,
    String,
    Text,
    JSON,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class for all models."""
    pass


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )


class UserProfileModel(Base):
    """
    User profile storage.
    
    Stores the parsed resume and profile information.
    """
    
    __tablename__ = "user_profiles"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    
    # Basic Info
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Profile Data (JSON-serialized from Pydantic)
    profile_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    
    # Resume File
    resume_file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    resume_filename: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    def __repr__(self) -> str:
        return f"<UserProfile(id={self.id}, name='{self.full_name}', email='{self.email}')>"


class ApplicationModel(Base):
    """
    Job application record.
    
    Stores complete application history including job info, emails, and results.
    """
    
    __tablename__ = "applications"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    
    # LangGraph Thread
    thread_id: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True
    )
    
    # User Reference
    user_email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True
    )
    
    # Job Information
    company: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    job_title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    hr_email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    job_location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    job_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Full job info (JSON-serialized JobInfo)
    job_info_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    
    # Email Content
    email_subject: Mapped[str] = mapped_column(String(500), nullable=False)
    email_body: Mapped[str] = mapped_column(Text, nullable=False)
    cover_letter: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Evaluation Results
    overall_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    evaluation_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    iteration_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # Status Tracking
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="started",
        index=True
    )
    # Status values: started, extracting, validating, generating, correcting,
    # evaluating, awaiting_approval, approved, rejected, sending, sent, failed
    
    # Send Information
    was_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    send_result_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    is_dry_run: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    # User Interaction
    user_approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    user_feedback: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    approval_action: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True
    )  # approve, edit, reject
    
    # Error Tracking
    errors: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    warnings: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Unique constraint: prevent duplicate applications to same job
    __table_args__ = (
        UniqueConstraint(
            'user_email',
            'company',
            'job_title',
            'hr_email',
            'is_dry_run',
            name='uq_application_per_job_and_send_mode'
        ),
    )
    
    def __repr__(self) -> str:
        return (
            f"<Application(id={self.id}, company='{self.company}', "
            f"job='{self.job_title}', status='{self.status}')>"
        )


class EmailLogModel(Base):
    """
    Email send log.
    
    Tracks all email sending attempts for auditing and rate limiting.
    """
    
    __tablename__ = "email_logs"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Reference
    application_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        index=True
    )
    thread_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Email Details
    from_email: Mapped[str] = mapped_column(String(255), nullable=False)
    to_email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    
    # Send Result
    success: Mapped[bool] = mapped_column(Boolean, nullable=False, index=True)
    message_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Metadata
    is_dry_run: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    send_method: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )  # smtp, gmail_api
    
    # Timestamps
    attempted_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        index=True
    )
    
    def __repr__(self) -> str:
        return (
            f"<EmailLog(id={self.id}, to='{self.to_email}', "
            f"success={self.success}, dry_run={self.is_dry_run})>"
        )


class GmailAccountModel(Base):
    __tablename__ = "gmail_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    encrypted_refresh_token: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )


class OAuthStateModel(Base):
    __tablename__ = "oauth_states"

    state: Mapped[str] = mapped_column(String(128), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    code_verifier: Mapped[str] = mapped_column(String(128), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)


class RateLimitModel(Base):
    """
    Rate limiting tracker.
    
    Tracks email sending to enforce daily limits.
    """
    
    __tablename__ = "rate_limits"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    user_email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True
    )
    date: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        index=True
    )  # Date only (truncated to day)
    
    email_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # Unique constraint: one record per user per day
    __table_args__ = (
        UniqueConstraint('user_email', 'date', name='uq_rate_limit_per_day'),
    )
    
    def __repr__(self) -> str:
        return (
            f"<RateLimit(user='{self.user_email}', date='{self.date.date()}', "
            f"count={self.email_count})>"
        )


class SharedJobModel(Base):
    __tablename__ = "shared_jobs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'hidden', 'expired')",
            name="ck_shared_job_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    posted_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    company: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    work_mode: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    employment_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    experience: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    salary: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    skills: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    requirements: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    responsibilities: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recipient_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    apply_link: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    deadline: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    fingerprint: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False, index=True
    )


class SharedJobReportModel(Base):
    __tablename__ = "shared_job_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    shared_job_id: Mapped[int] = mapped_column(
        ForeignKey("shared_jobs.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("shared_job_id", "user_id", name="uq_shared_job_report_user"),
    )


class SharedJobApplicationModel(Base):
    __tablename__ = "shared_job_applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    shared_job_id: Mapped[int] = mapped_column(
        ForeignKey("shared_jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    workflow_thread_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    __table_args__ = (
        UniqueConstraint(
            "shared_job_id", "user_id", name="uq_shared_job_application_user"
        ),
    )


class UserSettingsModel(Base):
    __tablename__ = "user_settings"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    dry_run: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    free_llm: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    rapid_ocr: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    llm_provider: Mapped[str] = mapped_column(String(20), default="groq", nullable=False)
    model_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    vision_model_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    temperature: Mapped[float] = mapped_column(Float, default=0.2, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


class UserApiKeyModel(Base):
    __tablename__ = "user_api_keys"
    __table_args__ = (
        UniqueConstraint("user_id", "provider", name="uq_user_api_key_provider"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(20), nullable=False)
    encrypted_key: Mapped[str] = mapped_column(Text, nullable=False)
    key_last4: Mapped[str] = mapped_column(String(4), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
