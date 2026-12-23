"""
Database package.

SQLAlchemy models, session management, and CRUD operations.
"""

from .crud import (
    ProfileEmailConflictError,
    check_duplicate_application,
    check_rate_limit,
    create_application,
    create_email_log,
    create_or_update_profile,
    get_active_profile,
    get_application_by_thread_id,
    get_applications,
    get_applications_count,
    get_or_create_rate_limit,
    get_profile_by_email,
    increment_rate_limit,
    update_application_approval,
    update_application_email,
    update_application_evaluation,
    update_application_send_result,
    update_application_status,
)
from .models import (
    ApplicationModel,
    Base,
    EmailLogModel,
    RateLimitModel,
    UserProfileModel,
)
from .session import (
    close_db,
    get_db,
    get_engine,
    get_session_factory,
    init_db,
)

__all__ = [
    # Models
    "Base",
    "UserProfileModel",
    "ApplicationModel",
    "EmailLogModel",
    "RateLimitModel",
    # Session
    "get_db",
    "get_engine",
    "get_session_factory",
    "init_db",
    "close_db",
    # CRUD
    "ProfileEmailConflictError",
    "create_or_update_profile",
    "get_profile_by_email",
    "get_active_profile",
    "create_application",
    "get_application_by_thread_id",
    "update_application_status",
    "update_application_email",
    "update_application_evaluation",
    "update_application_send_result",
    "update_application_approval",
    "check_duplicate_application",
    "get_applications",
    "get_applications_count",
    "create_email_log",
    "get_or_create_rate_limit",
    "increment_rate_limit",
    "check_rate_limit",
]
