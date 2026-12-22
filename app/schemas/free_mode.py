"""Structured output for the low-usage profile match and email draft call."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.email import MatchingResult


class FreeModeOutput(BaseModel):
    """Combined match recommendation and optional application email."""

    recommendation: Literal["apply", "do_not_apply"] = Field(
        description="Whether the candidate should apply for this job"
    )
    company: str = Field(description="Exact company name from the job posting")
    job_title: str = Field(description="Exact job title from the job posting")
    matching: MatchingResult = Field(description="Profile-to-job matching result")
    email_subject: str | None = Field(
        description="Email subject when recommendation is apply; otherwise null"
    )
    email_body: str | None = Field(
        description="Email body when recommendation is apply; otherwise null"
    )
