"""
API routes package.
"""

from .routes_apply import router as apply_router
from .routes_health import router as health_router
from .routes_profile import router as profile_router
from .routes_auth import router as auth_router
from .routes_email import router as email_router
from .routes_explore import router as explore_router
from .routes_settings import router as settings_router

__all__ = [
    "profile_router",
    "apply_router",
    "health_router",
    "auth_router",
    "email_router",
    "explore_router",
    "settings_router",
]
