"""
Job information extraction schemas.

These schemas define the structure of job postings extracted from text or images.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


class JobInfo(BaseModel):
    """
    Structured job information extracted from a job posting.
    
    This is the target schema for the Extractor Agent's structured output.
    """
    
    # Contact Information
    hr_emails: list[EmailStr] = Field(
        default_factory=list,
        description="HR or recruiter email addresses found in the posting"
    )
    company_email_domain: Optional[str] = Field(
        default=None,
        description="Company email domain if detected (e.g., 'acme.com')"
    )
    
    # Job Details
    job_title: str = Field(
        default="Unknown job title",
        description="Job title or position name",
    )
    company: str = Field(
        default="Unknown company",
        description="Company or organization name",
    )
    location: Optional[str] = Field(
        default=None,
        description="Job location (city, state, country, or 'Remote')"
    )
    work_mode: Optional[str] = Field(
        default=None,
        description="Work arrangement, such as remote, hybrid, or on-site"
    )
    
    # Job Description
    job_description: str = Field(
        default="Job description unavailable",
        description="Full job description text",
    )
    required_skills: list[str] = Field(
        default_factory=list,
        description="Required skills, technologies, or qualifications"
    )
    preferred_skills: list[str] = Field(
        default_factory=list,
        description="Preferred or nice-to-have skills"
    )
    requirements: Optional[list[str]] = Field(
        default=None,
        description="Job requirements stated in the posting"
    )
    responsibilities: Optional[list[str]] = Field(
        default=None,
        description="Responsibilities stated in the posting"
    )
    experience_required: Optional[str] = Field(
        default=None,
        description="Years of experience required (e.g., '3-5 years', 'Entry level')"
    )
    education_required: Optional[str] = Field(
        default=None,
        description="Education requirements (e.g., 'Bachelor's in CS')"
    )
    
    # Application Details
    application_instructions: Optional[str] = Field(
        default=None,
        description="Special instructions (e.g., 'Include job code JOB-123 in subject')"
    )
    application_deadline: Optional[datetime] = Field(
        default=None,
        description="Application deadline if mentioned"
    )
    job_code: Optional[str] = Field(
        default=None,
        description="Job requisition or reference code"
    )
    
    # Metadata
    salary_range: Optional[str] = Field(
        default=None,
        description="Salary or compensation range if mentioned"
    )
    job_type: Optional[str] = Field(
        default=None,
        description="Employment type (e.g., 'Full-time', 'Contract', 'Internship')"
    )
    apply_link: Optional[str] = Field(
        default=None,
        description="Application URL explicitly present in the posting"
    )
    
    # Extraction Quality
    confidence_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Extraction confidence (0.0-1.0)"
    )
    missing_fields: list[str] = Field(
        default_factory=list,
        description="List of fields that could not be extracted"
    )
    extraction_method: str = Field(
        default="text",
        description="Extraction method: 'text', 'vision', 'ocr', or 'hybrid'"
    )
    
    @field_validator("hr_emails", mode="after")
    @classmethod
    def deduplicate_emails(cls, v: list[EmailStr]) -> list[EmailStr]:
        """Remove duplicate emails while preserving order."""
        seen = set()
        result = []
        for email in v:
            email_lower = email.lower()
            if email_lower not in seen:
                seen.add(email_lower)
                result.append(email)
        return result

    @field_validator("company", "job_title", "job_description", mode="before")
    @classmethod
    def normalize_required_text(cls, value, info):
        """Replace blank required-text values with useful, explicit fallbacks."""
        text = str(value).strip() if value is not None else ""
        if text:
            return text

        fallbacks = {
            "company": "Unknown company",
            "job_title": "Unknown job title",
            "job_description": "Job description unavailable",
        }
        return fallbacks.get(info.field_name, "Unknown")
    
    @field_validator("required_skills", "preferred_skills", mode="after")
    @classmethod
    def clean_skills(cls, v: list[str]) -> list[str]:
        """Clean and deduplicate skills."""
        # Remove empty strings, strip whitespace, deduplicate
        cleaned = [skill.strip() for skill in v if skill.strip()]
        return list(dict.fromkeys(cleaned))  # Preserves order
    
    def has_valid_contact(self) -> bool:
        """Check if at least one valid email was extracted."""
        return len(self.hr_emails) > 0
    
    def is_complete(self) -> bool:
        """Check if the posting has enough details to identify and apply."""
        return (
            self.job_title
            and self.company
            and self.job_description
            and (self.has_valid_contact() or bool(self.apply_link))
        )
    
    def get_primary_email(self) -> Optional[EmailStr]:
        """Get the primary HR email (first in list)."""
        return self.hr_emails[0] if self.hr_emails else None


class JobInfoFallback(BaseModel):
    """
    Fallback schema when structured extraction partially fails.
    
    Used when LLM cannot extract all fields but provides partial information.
    """
    
    raw_text: str = Field(..., description="Original job posting text")
    extracted_emails: list[str] = Field(
        default_factory=list,
        description="Emails found via regex fallback"
    )
    partial_info: Optional[JobInfo] = Field(
        default=None,
        description="Partially extracted job info"
    )
    error_message: str = Field(
        ...,
        description="Reason for fallback"
    )
    needs_user_input: bool = Field(
        default=True,
        description="Whether user intervention is required"
    )


class ExtractionResult(BaseModel):
    """
    Complete extraction result including success status.
    
    Used internally by the Extractor Agent node.
    """
    
    success: bool = Field(..., description="Whether extraction succeeded")
    job_info: Optional[JobInfo] = Field(
        default=None,
        description="Extracted job information"
    )
    fallback: Optional[JobInfoFallback] = Field(
        default=None,
        description="Fallback data if extraction failed"
    )
    errors: list[str] = Field(
        default_factory=list,
        description="Errors encountered during extraction"
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Non-critical warnings"
    )
