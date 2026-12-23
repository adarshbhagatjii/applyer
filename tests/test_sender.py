"""
Tests for Email Sender (dry-run mode only).

These tests verify email sending logic without actually sending emails.
"""

import pytest

from app.schemas.email import EmailAttachment, EmailToSend
from app.tools.email_sender import email_sender


@pytest.mark.asyncio
async def test_send_email_dry_run():
    """Test email sending in dry-run mode."""
    
    # Ensure dry-run mode
    from app.config import settings
    original_dry_run = settings.dry_run
    settings.dry_run = True
    
    try:
        email = EmailToSend(
            to_email="test@example.com",
            subject="Test Application",
            body="This is a test email body.",
            body_format="plain",
            attachments=[]
        )
        
        result = await email_sender.send(email)
        
        assert result.success is True
        assert result.dry_run is True
        assert result.message_id is not None
        assert "dry-run" in result.message_id
        assert result.sent_at is not None
    
    finally:
        settings.dry_run = original_dry_run


@pytest.mark.asyncio
async def test_email_with_attachments_dry_run():
    """Test email with attachments in dry-run mode."""
    
    from app.config import settings
    original_dry_run = settings.dry_run
    settings.dry_run = True
    
    try:
        # Create a test attachment reference
        # (file doesn't need to exist in dry-run mode)
        attachment = EmailAttachment(
            filename="resume.pdf",
            file_path="/tmp/test_resume.pdf",
            content_type="application/pdf",
            size_bytes=1024
        )
        
        email = EmailToSend(
            to_email="hr@company.com",
            subject="Application for Software Engineer - REQ-2024",
            body="Please find my resume attached.",
            body_format="plain",
            attachments=[attachment]
        )
        
        result = await email_sender.send(email)
        
        assert result.success is True
        assert result.dry_run is True
    
    finally:
        settings.dry_run = original_dry_run


def test_validate_email_config():
    """Test email configuration validation."""
    
    from app.tools.email_sender import validate_email_config
    
    validation = validate_email_config()
    
    assert "valid" in validation
    assert "method" in validation
    assert validation["method"] in ["dry_run", "gmail_user"]
    assert "dry_run" in validation


def test_mime_message_creation():
    """Test MIME message structure creation."""
    
    email = EmailToSend(
        to_email="recipient@example.com",
        subject="Test Subject",
        body="Test body content",
        body_format="plain"
    )
    
    mime_msg = email_sender._create_mime_message(email)
    
    assert mime_msg["To"] == "recipient@example.com"
    assert mime_msg["Subject"] == "Test Subject"
    assert mime_msg["From"] is not None


def test_email_to_send_validation():
    """Test EmailToSend model validation."""
    
    # Valid email
    email = EmailToSend(
        to_email="valid@example.com",
        subject="Test",
        body="Body"
    )
    
    assert email.to_email == "valid@example.com"
    assert email.body_format == "plain"  # Default
    assert len(email.attachments) == 0  # Default empty list
    
    # Invalid email format should raise validation error
    with pytest.raises(Exception):  # Pydantic validation error
        EmailToSend(
            to_email="not-an-email",
            subject="Test",
            body="Body"
        )
