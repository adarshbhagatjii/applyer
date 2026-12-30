"""
AI Job Applier - FastAPI Application Entry Point.

Production-ready API server for agentic job application automation.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import (
    apply_router,
    auth_router,
    email_router,
    explore_router,
    settings_router,
    health_router,
    profile_router,
)
from app.config import settings
from app.db import close_db, init_db
from app.graph import get_application_graph, shutdown_graph
from app.utils.logging import api_logger, setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    
    Handles startup and shutdown events.
    
    Args:
        app: FastAPI application instance.
    """
    # Startup
    api_logger.info("Starting AI Job Applier API")
    
    # Setup logging
    setup_logging()
    
    # Initialize database
    api_logger.info("Initializing database")
    await init_db()
    
    # Initialize LangGraph
    api_logger.info("Initializing LangGraph workflow")
    await get_application_graph()
    
    # Validate configuration
    try:
        settings.validate_provider_config()
        api_logger.info(f"LLM provider configured: {settings.llm_provider}")
    except ValueError as e:
        api_logger.warning(f"LLM configuration issue: {e}")
    
    try:
        settings.validate_email_config()
        api_logger.info("Email configuration validated")
    except ValueError as e:
        api_logger.warning(f"Email configuration issue: {e}")
    
    # Log safety settings
    api_logger.info(
        "Safety settings",
        dry_run=settings.dry_run,
        auto_send=settings.auto_send,
        free_llm=settings.free_llm,
        max_emails_per_day=settings.max_emails_per_day
    )
    
    if not settings.dry_run:
        api_logger.warning("DRY_RUN is disabled - emails will actually be sent!")
    
    if settings.auto_send:
        api_logger.warning(
            "AUTO_SEND is enabled - this bypasses human approval! "
            "NOT RECOMMENDED for production."
        )
    
    api_logger.info(f"{settings.app_name} v{settings.app_version} started successfully")
    
    yield
    
    # Shutdown
    api_logger.info("Shutting down AI Job Applier API")
    
    # Cleanup database
    await close_db()
    
    # Cleanup graph
    await shutdown_graph()
    
    api_logger.info("Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
    AI-powered job application automation system.
    
    ## Features
    
    - **Multi-Agent Workflow**: Extract job info, match profile, generate email, evaluate quality
    - **Human-in-the-Loop**: Mandatory approval before sending (safety first!)
    - **Vision Support**: Extract job details from screenshots
    - **LLM Flexibility**: OpenAI, Anthropic, or Google/Gemini
    - **Quality Control**: 6-dimension evaluation with iteration loops
    - **Safety Features**: Dry-run mode, rate limiting, duplicate checking, hallucination detection
    
    ## Workflow
    
    1. Upload your resume (`POST /profile/resume`)
    2. Submit job posting (`POST /apply/text` or `/apply/image`)
    3. System extracts, matches, generates, and evaluates email
    4. Review draft (`GET /apply/{thread_id}`)
    5. Approve, edit, or reject (`POST /apply/{thread_id}/approve`)
    6. Email sent (if approved)
    
    ## Safety
    
    - **DRY_RUN=true** by default (no actual sends)
    - **AUTO_SEND=false** by default (human approval required)
    - Rate limiting enforced
    - Duplicate application prevention
    - Hallucination detection in emails
    """,
    lifespan=lifespan,
    debug=settings.debug,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Handle unexpected exceptions gracefully.
    
    Args:
        request: The request that caused the exception.
        exc: The exception that was raised.
        
    Returns:
        JSON error response.
    """
    api_logger.error(
        f"Unhandled exception: {exc}",
        path=request.url.path,
        method=request.method,
        exc_info=True
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "type": type(exc).__name__,
            "message": str(exc) if settings.debug else "An error occurred"
        }
    )


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """
    Log all HTTP requests.
    
    Args:
        request: The incoming request.
        call_next: The next middleware or route handler.
        
    Returns:
        The response from the next handler.
    """
    api_logger.info(
        f"{request.method} {request.url.path}",
        client=request.client.host if request.client else "unknown"
    )
    
    response = await call_next(request)
    
    api_logger.info(
        f"{request.method} {request.url.path} -> {response.status_code}"
    )
    
    return response


# Include routers
app.include_router(health_router)
app.include_router(profile_router)
app.include_router(apply_router)
app.include_router(auth_router)
app.include_router(email_router)
app.include_router(explore_router)
app.include_router(settings_router)


# Root endpoint
@app.get("/")
async def root():
    """
    Root endpoint with API information.
    
    Returns:
        API metadata.
    """
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "description": "AI-powered job application automation",
        "docs": "/docs",
        "health": "/health",
        "endpoints": {
            "profile": {
                "upload_resume": "POST /profile/resume",
                "get_profile": "GET /profile",
                "update_profile": "PUT /profile"
            },
            "application": {
                "apply_text": "POST /apply/text",
                "apply_image": "POST /apply/image",
                "get_status": "GET /apply/{thread_id}",
                "approve": "POST /apply/{thread_id}/approve",
                "history": "GET /apply"
            },
            "explore": {
                "list_jobs": "GET /explore",
                "get_job": "GET /explore/{job_id}",
                "apply": "POST /explore/{job_id}/apply",
                "report": "POST /explore/{job_id}/report",
                "delete": "DELETE /explore/{job_id}",
            }
        },
        "safety": {
            "dry_run": settings.dry_run,
            "auto_send": settings.auto_send,
            "max_emails_per_day": settings.max_emails_per_day
        },
        "configuration": {
            "llm_provider": settings.llm_provider,
            "min_evaluation_score": settings.min_evaluation_score,
            "max_correction_iterations": settings.max_correction_iterations
        }
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
