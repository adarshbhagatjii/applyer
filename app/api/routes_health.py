"""
Health check and system status routes.
"""

from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.config import settings
from app.db import get_db
from app.schemas.api_models import HealthResponse
from app.tools.email_sender import validate_email_config
from app.utils.llm_factory import validate_llm_config
from app.utils.logging import api_logger

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db)) -> HealthResponse:
    """
    Health check endpoint.
    
    Returns system status and configuration information.
    
    Args:
        db: Database session.
        
    Returns:
        Health status.
    """
    api_logger.debug("Health check requested")
    
    # Check database connection
    database_connected = True
    try:
        # Simple query to test connection
        await db.execute(text("SELECT 1"))
    except Exception as e:
        api_logger.error(f"Database health check failed: {e}")
        database_connected = False
    
    return HealthResponse(
        status="ok" if database_connected else "degraded",
        version=settings.app_version,
        llm_provider=settings.llm_provider,
        database_connected=database_connected,
        timestamp=datetime.utcnow()
    )


@router.get("/health/detailed")
async def detailed_health_check(db: AsyncSession = Depends(get_db)):
    """
    Detailed health check with component status.
    
    Returns detailed status of all system components.
    
    Args:
        db: Database session.
        
    Returns:
        Detailed health information.
    """
    api_logger.debug("Detailed health check requested")
    
    # Database check
    database_status = {"connected": False, "error": None}
    try:
        await db.execute(text("SELECT 1"))
        database_status["connected"] = True
    except Exception as e:
        database_status["error"] = str(e)
    
    # LLM check
    llm_status = validate_llm_config()
    
    # Email check
    email_status = validate_email_config()
    
    # Overall status
    all_ok = (
        database_status["connected"]
        and llm_status.get("valid")
        and email_status.get("valid")
    )
    
    return {
        "status": "ok" if all_ok else "degraded",
        "version": settings.app_version,
        "timestamp": datetime.utcnow().isoformat(),
        "components": {
            "database": database_status,
            "llm": llm_status,
            "email": email_status,
        },
        "configuration": {
            "llm_provider": settings.llm_provider,
            "dry_run": settings.dry_run,
            "auto_send": settings.auto_send,
            "max_emails_per_day": settings.max_emails_per_day,
            "min_evaluation_score": settings.min_evaluation_score,
            "max_correction_iterations": settings.max_correction_iterations,
        }
    }
