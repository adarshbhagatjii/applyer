"""
Profile and resume management routes.
"""

from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import (
    ProfileEmailConflictError,
    create_or_update_profile,
    get_active_profile,
    get_db,
)
from app.schemas.api_models import ProfileResponse, ResumeUploadResponse
from app.schemas.profile import ProfileUpdate, UserProfile
from app.tools.resume_parser import parse_resume, resume_parser
from app.utils.logging import api_logger
from app.auth import get_current_user
from app.db.models import UserModel

router = APIRouter(prefix="/profile", tags=["Profile"])


@router.post("/resume", response_model=ResumeUploadResponse)
async def upload_resume(
    file: UploadFile = File(...),
    email: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
) -> ResumeUploadResponse:
    """
    Upload and parse resume PDF.
    
    Extracts structured profile information from the resume.
    
    Args:
        file: PDF resume file.
        email: User email (optional, extracted from resume if not provided).
        db: Database session.
        
    Returns:
        Parsed profile data.
    """
    api_logger.info("Resume upload", filename=file.filename)
    
    # Validate file type
    if not file.filename.endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )
    
    # Validate file size
    contents = await file.read()
    file_size_mb = len(contents) / (1024 * 1024)
    
    if file_size_mb > settings.max_resume_size_mb:
        raise HTTPException(
            status_code=400,
            detail=f"File too large: {file_size_mb:.1f}MB (max: {settings.max_resume_size_mb}MB)"
        )
    
    try:
        # Save file
        resume_dir = settings.resume_upload_dir
        resume_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate unique filename
        import uuid
        unique_filename = f"{uuid.uuid4()}_{file.filename}"
        file_path = resume_dir / unique_filename
        
        with open(file_path, "wb") as f:
            f.write(contents)
        
        api_logger.info("Resume saved", path=str(file_path))
        
        # Parse resume
        profile = parse_resume(file_path, default_email=email or user.email)
        
        # Save to database
        await create_or_update_profile(
            db=db,
            profile=profile,
            resume_path=str(file_path),
            resume_filename=file.filename,
            user_id=user.id,
        )
        
        api_logger.info(
            "Profile created/updated",
            name=profile.full_name,
            email=profile.email
        )
        
        return ResumeUploadResponse(
            success=True,
            profile_id=profile.email,
            parsed_profile=profile,
            warnings=[],
            message="Resume uploaded and parsed successfully"
        )
    
    except ProfileEmailConflictError as e:
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=409, detail=str(e)) from e
    except Exception as e:
        api_logger.error(f"Resume upload failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process resume: {str(e)}"
        )


@router.get("", response_model=ProfileResponse)
async def get_profile(
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
) -> ProfileResponse:
    """
    Get active user profile.
    
    Returns the most recently updated profile.
    
    Args:
        db: Database session.
        
    Returns:
        User profile data.
    """
    api_logger.info("Getting active profile")
    
    profile_model = await get_active_profile(db, user_id=user.id)
    
    if not profile_model:
        raise HTTPException(
            status_code=404,
            detail="No profile found. Please upload a resume first."
        )
    
    # Deserialize profile data
    profile = UserProfile(**profile_model.profile_data)
    
    return ProfileResponse(
        profile=profile,
        last_updated=profile_model.updated_at
    )


@router.put("", response_model=ProfileResponse)
async def update_profile(
    updates: ProfileUpdate,
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
) -> ProfileResponse:
    """
    Update user profile fields.
    
    Allows updating specific fields without re-uploading resume.
    
    Args:
        updates: Fields to update.
        db: Database session.
        
    Returns:
        Updated profile data.
    """
    api_logger.info("Updating profile")
    
    profile_model = await get_active_profile(db, user_id=user.id)
    
    if not profile_model:
        raise HTTPException(
            status_code=404,
            detail="No profile found. Please upload a resume first."
        )
    
    try:
        # Deserialize current profile
        profile = UserProfile(**profile_model.profile_data)
        
        # Apply updates
        update_data = updates.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            if hasattr(profile, key):
                setattr(profile, key, value)
        
        # Save updated profile
        await create_or_update_profile(
            db=db,
            profile=profile,
            resume_path=profile_model.resume_file_path,
            resume_filename=profile_model.resume_filename,
            user_id=user.id,
        )
        
        api_logger.info("Profile updated", fields=list(update_data.keys()))
        
        return ProfileResponse(
            profile=profile,
            last_updated=profile_model.updated_at
        )
    
    except Exception as e:
        api_logger.error(f"Profile update failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update profile: {str(e)}"
        )
