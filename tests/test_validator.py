"""
Tests for email validation logic.
"""

import pytest

from app.tools.email_validator import email_validator


def test_validate_format_valid():
    """Test valid email format validation."""
    
    valid_emails = [
        "user@example.com",
        "john.doe@company.co.uk",
        "test+tag@domain.com",
        "first.last@sub.domain.com",
    ]
    
    for email in valid_emails:
        assert email_validator.validate_format(email) is True


def test_validate_format_invalid():
    """Test invalid email format validation."""
    
    invalid_emails = [
        "not-an-email",
        "@example.com",
        "user@",
        "user @example.com",
        "user@.com",
        "",
        None,
    ]
    
    for email in invalid_emails:
        assert email_validator.validate_format(email) is False


def test_extract_emails_from_text():
    """Test email extraction from text."""
    
    text = """
    Contact us at info@company.com or support@company.com
    
    For jobs, email careers@company.com
    
    Our website: https://company.com
    Invalid: not-an-email@
    """
    
    emails = email_validator.extract_emails_from_text(text)
    
    assert len(emails) >= 3
    assert "info@company.com" in emails
    assert "support@company.com" in emails
    assert "careers@company.com" in emails


def test_extract_domain():
    """Test domain extraction from email."""
    
    assert email_validator.extract_domain("user@example.com") == "example.com"
    assert email_validator.extract_domain("test@sub.domain.co.uk") == "sub.domain.co.uk"
    assert email_validator.extract_domain("invalid") is None


def test_is_common_provider():
    """Test common email provider detection."""
    
    common = [
        "user@gmail.com",
        "test@yahoo.com",
        "person@outlook.com",
    ]
    
    not_common = [
        "employee@company.com",
        "hr@startup.io",
    ]
    
    for email in common:
        assert email_validator.is_common_provider(email) is True
    
    for email in not_common:
        assert email_validator.is_common_provider(email) is False


def test_validate_full():
    """Test full email validation."""
    
    # Valid format email
    result = email_validator.validate_full("test@example.com")
    
    assert result["format_valid"] is True
    assert "valid" in result
    
    # Invalid format
    result = email_validator.validate_full("not-an-email")
    
    assert result["format_valid"] is False
    assert result["valid"] is False
    assert len(result["errors"]) > 0
