"""
User profile and resume schemas.

Represents the user's parsed resume and profile information.
"""

from datetime import date
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, HttpUrl, field_serializer


class Education(BaseModel):
    """Educational background entry."""
    
    institution: str = Field(..., description="University or school name")
    degree: str = Field(..., description="Degree type (e.g., 'B.S. Computer Science')")
    field_of_study: Optional[str] = Field(
        default=None,
        description="Major or field of study"
    )
    start_date: Optional[date] = Field(default=None, description="Start date")
    end_date: Optional[date] = Field(default=None, description="End date or expected")
    gpa: Optional[str] = Field(default=None, description="GPA if mentioned")
    honors: list[str] = Field(
        default_factory=list,
        description="Honors, awards, or distinctions"
    )


class WorkExperience(BaseModel):
    """Work experience entry."""
    
    company: str = Field(..., description="Company or organization name")
    position: str = Field(..., description="Job title or position")
    location: Optional[str] = Field(default=None, description="Job location")
    start_date: Optional[date] = Field(default=None, description="Start date")
    end_date: Optional[date] = Field(
        default=None,
        description="End date (None if current)"
    )
    is_current: bool = Field(default=False, description="Currently working here")
    description: str = Field(
        default="",
        description="Job description and responsibilities"
    )
    achievements: list[str] = Field(
        default_factory=list,
        description="Key achievements and accomplishments"
    )
    technologies: list[str] = Field(
        default_factory=list,
        description="Technologies and tools used"
    )


class Project(BaseModel):
    """Personal or academic project."""
    
    name: str = Field(..., description="Project name")
    description: str = Field(..., description="Project description")
    technologies: list[str] = Field(
        default_factory=list,
        description="Technologies used"
    )
    url: Optional[HttpUrl] = Field(default=None, description="Project URL or demo")
    start_date: Optional[date] = Field(default=None, description="Start date")
    end_date: Optional[date] = Field(default=None, description="End date")

    @field_serializer("url")
    def serialize_url(self, value: Optional[HttpUrl]) -> Optional[str]:
        return str(value) if value is not None else None


class Certification(BaseModel):
    """Professional certification or license."""
    
    name: str = Field(..., description="Certification name")
    issuing_organization: str = Field(..., description="Issuing body")
    issue_date: Optional[date] = Field(default=None, description="Date obtained")
    expiry_date: Optional[date] = Field(default=None, description="Expiration date")
    credential_id: Optional[str] = Field(default=None, description="Credential ID")
    credential_url: Optional[HttpUrl] = Field(
        default=None,
        description="Verification URL"
    )

    @field_serializer("credential_url")
    def serialize_credential_url(self, value: Optional[HttpUrl]) -> Optional[str]:
        return str(value) if value is not None else None


class UserProfile(BaseModel):
    """
    Complete user profile parsed from resume.
    
    This is the core data structure used for job matching.
    """
    
    # Personal Information
    full_name: str = Field(..., description="Full name", min_length=1)
    email: EmailStr = Field(..., description="Contact email")
    phone: Optional[str] = Field(default=None, description="Phone number")
    location: Optional[str] = Field(
        default=None,
        description="Current location (city, state)"
    )
    
    # Links
    linkedin_url: Optional[HttpUrl] = Field(default=None, description="LinkedIn profile")
    github_url: Optional[HttpUrl] = Field(default=None, description="GitHub profile")
    portfolio_url: Optional[HttpUrl] = Field(default=None, description="Portfolio website")
    other_urls: list[HttpUrl] = Field(
        default_factory=list,
        description="Other relevant URLs"
    )

    @field_serializer("linkedin_url", "github_url", "portfolio_url")
    def serialize_optional_url(self, value: Optional[HttpUrl]) -> Optional[str]:
        return str(value) if value is not None else None

    @field_serializer("other_urls")
    def serialize_other_urls(self, value: list[HttpUrl]) -> list[str]:
        return [str(url) for url in value]
    
    # Professional Summary
    summary: Optional[str] = Field(
        default=None,
        description="Professional summary or objective"
    )
    
    # Experience and Education
    work_experience: list[WorkExperience] = Field(
        default_factory=list,
        description="Work history"
    )
    education: list[Education] = Field(
        default_factory=list,
        description="Educational background"
    )
    
    # Skills
    technical_skills: list[str] = Field(
        default_factory=list,
        description="Technical skills and technologies"
    )
    soft_skills: list[str] = Field(
        default_factory=list,
        description="Soft skills (communication, leadership, etc.)"
    )
    languages: list[str] = Field(
        default_factory=list,
        description="Spoken languages"
    )
    
    # Additional Sections
    projects: list[Project] = Field(
        default_factory=list,
        description="Personal or academic projects"
    )
    certifications: list[Certification] = Field(
        default_factory=list,
        description="Professional certifications"
    )
    publications: list[str] = Field(
        default_factory=list,
        description="Publications, papers, or articles"
    )
    awards: list[str] = Field(
        default_factory=list,
        description="Awards and honors"
    )
    volunteer_work: list[str] = Field(
        default_factory=list,
        description="Volunteer experience"
    )
    
    # Metadata
    resume_file_path: Optional[str] = Field(
        default=None,
        description="Path to original resume PDF"
    )
    parsed_at: Optional[date] = Field(
        default=None,
        description="When the resume was parsed"
    )
    
    def get_total_experience_years(self) -> float:
        """
        Calculate total years of work experience.
        
        Returns:
            Approximate years of experience.
        """
        from datetime import datetime
        
        total_days = 0
        for exp in self.work_experience:
            if exp.start_date:
                end = exp.end_date or datetime.now().date()
                days = (end - exp.start_date).days
                total_days += max(0, days)
        
        return round(total_days / 365.25, 1)
    
    def get_all_skills(self) -> list[str]:
        """Get combined list of all skills."""
        all_skills = set()
        all_skills.update(self.technical_skills)
        all_skills.update(self.soft_skills)
        
        # Extract skills from work experience
        for exp in self.work_experience:
            all_skills.update(exp.technologies)
        
        # Extract skills from projects
        for proj in self.projects:
            all_skills.update(proj.technologies)
        
        return sorted(all_skills)
    
    def get_recent_positions(self, n: int = 3) -> list[WorkExperience]:
        """
        Get the N most recent work positions.
        
        Args:
            n: Number of positions to return.
            
        Returns:
            List of recent work experiences.
        """
        # Sort by end_date (None = current, should be first)
        sorted_exp = sorted(
            self.work_experience,
            key=lambda x: x.end_date or date.max,
            reverse=True
        )
        return sorted_exp[:n]
    
    def get_key_achievements(self, max_items: int = 5) -> list[str]:
        """
        Extract top achievements across all experiences.
        
        Args:
            max_items: Maximum number of achievements to return.
            
        Returns:
            List of achievement strings.
        """
        all_achievements = []
        
        for exp in self.work_experience:
            all_achievements.extend(exp.achievements)
        
        # Return most recent achievements up to max_items
        return all_achievements[:max_items]


class ProfileUpdate(BaseModel):
    """Schema for updating user profile fields."""
    
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    summary: Optional[str] = None
    linkedin_url: Optional[HttpUrl] = None
    github_url: Optional[HttpUrl] = None
    portfolio_url: Optional[HttpUrl] = None
    technical_skills: Optional[list[str]] = None
    soft_skills: Optional[list[str]] = None
