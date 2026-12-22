"""
Pydantic schemas package.

All request/response models and data schemas.
"""

from .api_models import (
    ApplyImageRequest,
    ApplyTextRequest,
    ApplicationDetailResponse,
    ApplicationHistoryItem,
    ApplicationHistoryResponse,
    ApplicationStartResponse,
    ApplicationStatusResponse,
    ApprovalAction,
    ApprovalResponse,
    HealthResponse,
    ProfileResponse,
    ResumeUploadResponse,
)
from .email import (
    CorrectedEmail,
    CoverLetter,
    EmailAttachment,
    EmailCritique,
    EmailDraft,
    EmailSendResult,
    EmailToSend,
    MatchingResult,
)
from .evaluation import (
    EmailEvaluation,
    EvaluationHistory,
    ScoreDimension,
)
from .job_info import (
    ExtractionResult,
    JobInfo,
    JobInfoFallback,
)
from .profile import (
    Certification,
    Education,
    ProfileUpdate,
    Project,
    UserProfile,
    WorkExperience,
)

__all__ = [
    # API Models
    "ApplyImageRequest",
    "ApplyTextRequest",
    "ApplicationDetailResponse",
    "ApplicationHistoryItem",
    "ApplicationHistoryResponse",
    "ApplicationStartResponse",
    "ApplicationStatusResponse",
    "ApprovalAction",
    "ApprovalResponse",
    "HealthResponse",
    "ProfileResponse",
    "ResumeUploadResponse",
    # Email
    "CorrectedEmail",
    "CoverLetter",
    "EmailAttachment",
    "EmailCritique",
    "EmailDraft",
    "EmailSendResult",
    "EmailToSend",
    "MatchingResult",
    # Evaluation
    "EmailEvaluation",
    "EvaluationHistory",
    "ScoreDimension",
    # Job Info
    "ExtractionResult",
    "JobInfo",
    "JobInfoFallback",
    # Profile
    "Certification",
    "Education",
    "ProfileUpdate",
    "Project",
    "UserProfile",
    "WorkExperience",
]
