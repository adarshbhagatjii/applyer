"""
API routes package.
"""

from .routes_apply import router as apply_router
from .routes_health import router as health_router
from .routes_profile import router as profile_router

__all__ = [
    "profile_router",
    "apply_router",
    "health_router",
]
