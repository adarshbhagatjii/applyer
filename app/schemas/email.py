"""
Email and application schemas.

Schemas for email generation, correction, and sending.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class EmailDraft(BaseModel):
    """
    Generated email draft.
    
    Output from the Generator Agent.
    """
    
    subject: str = Field(
        ...,
        description="Email subject line",
        min_length=1,
        max_length=200
    )
    body: str = Field(
        ...,
        description="Email body content",
        min_length=10
    )
    tone: str = Field(
        default="professional",
        description="Tone used (e.g., 'professional', 'enthusiastic', 'formal')"
    )
    personalization_elements: list[str] = Field(
        default_factory=list,
        description="Elements personalized to this job (company name, role, etc.)"
    )
    highlighted_skills: list[str] = Field(
        default_factory=list,
        description="Skills/experiences highlighted in the email"
    )
    includes_instructions: bool = Field(
        default=False,
        description="Whether application instructions were followed"
    )
    word_count: int = Field(default=0, description="Body word count")
    
    def model_post_init(self, __context) -> None:
        """Calculate word count after initialization."""
        if not self.word_count:
            self.word_count = len(self.body.split())


class CoverLetter(BaseModel):
    """
    Optional cover letter.
    
    Generated alongside or instead of email body for formal applications.
    """
    
    content: str = Field(
        ...,
        description="Full cover letter content",
        min_length=50
    )
    format: str = Field(
        default="plain_text",
        description="Format: 'plain_text', 'html', or 'markdown'"
    )
    paragraphs: int = Field(default=0, description="Number of paragraphs")
    
    def model_post_init(self, __context) -> None:
        """Calculate paragraph count."""
        if not self.paragraphs:
            self.paragraphs = len([p for p in self.content.split('\n\n') if p.strip()])


class EmailCritique(BaseModel):
    """
    Critique from the Corrector Agent.
    
    Identifies issues and suggests improvements.
    """
    
    grammar_issues: list[str] = Field(
        default_factory=list,
        description="Grammar, spelling, or punctuation errors"
    )
    tone_issues: list[str] = Field(
        default_factory=list,
        description="Tone problems (too casual, too aggressive, etc.)"
    )
    length_issues: list[str] = Field(
        default_factory=list,
        description="Length concerns (too short, too verbose)"
    )
    hallucination_warnings: list[str] = Field(
        default_factory=list,
        description="Claims not supported by user profile (CRITICAL)"
    )
    missing_instructions: list[str] = Field(
        default_factory=list,
        description="Job application instructions not followed"
    )
    spam_indicators: list[str] = Field(
        default_factory=list,
        description="Elements that might trigger spam filters"
    )
    improvement_suggestions: list[str] = Field(
        default_factory=list,
        description="General suggestions for improvement"
    )
    
    overall_assessment: str = Field(
        default="needs_work",
        description="Overall: 'excellent', 'good', 'needs_work', 'major_issues'"
    )
    
    def has_critical_issues(self) -> bool:
        """Check if there are blocking issues."""
        return len(self.hallucination_warnings) > 0 or len(self.missing_instructions) > 0
    
    def issue_count(self) -> int:
        """Total number of issues found."""
        return (
            len(self.grammar_issues)
            + len(self.tone_issues)
            + len(self.length_issues)
            + len(self.hallucination_warnings)
            + len(self.missing_instructions)
            + len(self.spam_indicators)
        )


class CorrectedEmail(BaseModel):
    """
    Corrected email from the Corrector Agent.
    
    Includes both the critique and the improved version.
    """
    
    critique: EmailCritique = Field(..., description="Issues identified")
    corrected_draft: EmailDraft = Field(..., description="Improved email draft")
    changes_made: list[str] = Field(
        default_factory=list,
        description="Summary of changes applied"
    )
    corrector_notes: Optional[str] = Field(
        default=None,
        description="Additional notes from the corrector"
    )


class MatchingResult(BaseModel):
    """
    Job-profile matching result from the Matcher Agent.
    
    Analyzes fit between user profile and job requirements.
    """
    
    matched_skills: list[str] = Field(
        default_factory=list,
        description="Skills from profile that match job requirements"
    )
    missing_skills: list[str] = Field(
        default_factory=list,
        description="Required skills not in user profile (skill gaps)"
    )
    transferable_skills: list[str] = Field(
        default_factory=list,
        description="Skills that can transfer even if not exact matches"
    )
    relevant_experiences: list[str] = Field(
        default_factory=list,
        description="Work experiences relevant to this job"
    )
    top_achievements: list[str] = Field(
        default_factory=list,
        description="Top 3-5 achievements to highlight for this role"
    )
    match_score: float = Field(
        default=0.0,
        ge=0.0,
        le=10.0,
        description="Overall match score (0-10)"
    )
    match_summary: str = Field(
        default="",
        description="Summary of the match analysis"
    )
    recommendation: str = Field(
        default="apply",
        description="Recommendation: 'strong_fit', 'apply', 'stretch', 'poor_fit'"
    )
    gaps_to_address: list[str] = Field(
        default_factory=list,
        description="Skill gaps that should be addressed in the application"
    )


class EmailAttachment(BaseModel):
    """Email attachment metadata."""
    
    filename: str = Field(..., description="Attachment filename")
    content_type: str = Field(
        default="application/pdf",
        description="MIME content type"
    )
    file_path: str = Field(..., description="Path to file on disk")
    size_bytes: int = Field(default=0, ge=0, description="File size in bytes")


class EmailToSend(BaseModel):
    """
    Complete email ready to send.
    
    Used by the Sender Tool.
    """
    
    to_email: EmailStr = Field(..., description="Recipient email address")
    to_name: Optional[str] = Field(default=None, description="Recipient name")
    subject: str = Field(..., description="Email subject")
    body: str = Field(..., description="Email body (plain text or HTML)")
    body_format: str = Field(
        default="plain",
        description="Body format: 'plain' or 'html'"
    )
    attachments: list[EmailAttachment] = Field(
        default_factory=list,
        description="File attachments (resume, cover letter)"
    )
    cc: list[EmailStr] = Field(
        default_factory=list,
        description="CC recipients"
    )
    bcc: list[EmailStr] = Field(
        default_factory=list,
        description="BCC recipients"
    )
    reply_to: Optional[EmailStr] = Field(
        default=None,
        description="Reply-to address (if different from sender)"
    )


class EmailSendResult(BaseModel):
    """
    Result of email send operation.
    
    Returned by the Sender Tool.
    """
    
    success: bool = Field(..., description="Whether send succeeded")
    message_id: Optional[str] = Field(
        default=None,
        description="Message ID from email server"
    )
    sent_at: Optional[datetime] = Field(
        default=None,
        description="Timestamp when sent"
    )
    dry_run: bool = Field(
        default=True,
        description="Whether this was a dry run (not actually sent)"
    )
    error_message: Optional[str] = Field(
        default=None,
        description="Error message if send failed"
    )
    smtp_response: Optional[str] = Field(
        default=None,
        description="Raw SMTP server response"
    )
    retry_count: int = Field(
        default=0,
        ge=0,
        description="Number of retry attempts made"
    )
