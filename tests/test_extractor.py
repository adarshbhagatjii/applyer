"""
Tests for Extractor Agent.

Tests job information extraction from text input.
"""

import pytest
from langchain_core.prompts import ChatPromptTemplate

from app.agents.extractor import extractor_agent
from app.schemas.job_info import JobInfo


def test_job_info_normalizes_blank_required_text():
    """Blank model output should not invalidate the whole structured extraction."""
    job_info = JobInfo.model_validate({
        "company": "",
        "job_title": "",
        "job_description": "",
    })

    assert job_info.company == "Unknown company"
    assert job_info.job_title == "Unknown job title"
    assert job_info.job_description == "Job description unavailable"


def test_extractor_prompt_escapes_json_braces():
    """Ensure JSON examples do not become LangChain template variables."""
    prompt = ChatPromptTemplate.from_messages([
        ("system", extractor_agent.system_prompt),
        ("human", "Extract job information from this posting:\n\n{text}")
    ])

    rendered = prompt.invoke({"text": "Senior Engineer at Acme"})
    system_text = rendered.messages[0].content

    assert "HR/recruiter emails" in system_text
    assert "Senior Engineer at Acme" in rendered.messages[1].content


@pytest.mark.asyncio
async def test_extract_from_text_basic():
    """Test basic text extraction with all required fields."""
    
    text = """
    Senior Software Engineer - Full Stack
    Acme Corporation | San Francisco, CA | Remote-friendly
    
    About the Role:
    We're seeking a talented Senior Software Engineer to join our platform team.
    
    Requirements:
    - 5+ years of software development experience
    - Strong proficiency in Python, JavaScript, React
    - Experience with AWS, Docker, Kubernetes
    - BS in Computer Science or equivalent
    
    To Apply:
    Send your resume to jobs@acme.com with "SR-ENG-2024" in the subject line.
    
    Compensation: $150k-$200k + equity
    """
    
    result = await extractor_agent.extract_from_text(text)
    
    assert result.success is True
    assert result.job_info is not None
    
    job_info = result.job_info
    assert job_info.company == "Acme Corporation"
    assert "Senior Software Engineer" in job_info.job_title
    assert len(job_info.hr_emails) > 0
    assert "jobs@acme.com" in [email.lower() for email in job_info.hr_emails]
    assert job_info.location is not None
    assert job_info.confidence_score > 0.5


@pytest.mark.asyncio
async def test_extract_skills():
    """Test skill extraction from job posting."""
    
    text = """
    Software Developer Position
    TechCorp Inc.
    
    Required Skills:
    - Python, Django, FastAPI
    - React, TypeScript
    - PostgreSQL, Redis
    - Docker, Kubernetes, AWS
    
    Contact: hiring@techcorp.com
    """
    
    result = await extractor_agent.extract_from_text(text)
    
    assert result.success is True
    job_info = result.job_info
    
    # Check that some skills were extracted
    assert len(job_info.required_skills) > 0
    
    # Verify specific skills (case-insensitive check)
    skills_lower = [s.lower() for s in job_info.required_skills]
    assert any("python" in s for s in skills_lower)


@pytest.mark.asyncio
async def test_extract_application_instructions():
    """Test extraction of application instructions."""
    
    text = """
    Data Scientist Role at ML Company
    
    To apply, please email your resume to careers@mlcompany.com
    with the subject line "DS-2024-Q1 Application"
    
    Include:
    - Resume
    - Portfolio of ML projects
    - Expected salary range
    """
    
    result = await extractor_agent.extract_from_text(text)
    
    assert result.success is True
    job_info = result.job_info
    
    assert job_info.application_instructions is not None
    assert "careers@mlcompany.com" in job_info.hr_emails


@pytest.mark.asyncio
async def test_extract_missing_email():
    """Test handling of missing email address."""
    
    text = """
    Generic Job Posting
    Some Company
    
    We're hiring a developer.
    Experience with programming required.
    """
    
    result = await extractor_agent.extract_from_text(text)
    
    # Should succeed with extraction but flag missing email
    if result.success:
        assert len(result.job_info.hr_emails) == 0 or result.job_info.confidence_score < 0.8
    else:
        # Or fail gracefully
        assert result.errors is not None


@pytest.mark.asyncio
async def test_extract_job_code():
    """Test extraction of job requisition code."""
    
    text = """
    Backend Engineer (REQ-2024-456)
    StartupX
    
    Apply to: jobs@startupx.io
    Reference: REQ-2024-456 in your application
    """
    
    result = await extractor_agent.extract_from_text(text)
    
    assert result.success is True
    job_info = result.job_info
    
    # Job code should be extracted
    assert job_info.job_code is not None
    assert "REQ-2024-456" in job_info.job_code or "2024-456" in job_info.job_code
