"""
Email validation tool.

Validates email addresses with regex and optional DNS/MX record checks.
"""

import re
from typing import Optional

import dns.resolver

from app.config import settings
from app.utils.logging import tool_logger


class EmailValidator:
    """
    Email address validator with DNS/MX checking.
    
    Provides multiple levels of validation:
    1. Format validation (regex)
    2. Domain validation (DNS lookup)
    3. MX record validation (mail server existence)
    """
    
    # RFC 5322 compliant email regex (simplified)
    EMAIL_REGEX = re.compile(
        r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    )
    
    def __init__(self):
        """Initialize email validator."""
        self.logger = tool_logger
    
    def validate_format(self, email: str) -> bool:
        """
        Validate email format using regex.
        
        Args:
            email: Email address to validate.
            
        Returns:
            True if format is valid.
        """
        if not email or not isinstance(email, str):
            return False
        
        email = email.strip().lower()
        return bool(self.EMAIL_REGEX.match(email))
    
    def validate_domain(self, email: str) -> tuple[bool, Optional[str]]:
        """
        Validate that email domain exists (DNS check).
        
        Args:
            email: Email address to validate.
            
        Returns:
            Tuple of (is_valid, error_message).
        """
        if not self.validate_format(email):
            return False, "Invalid email format"
        
        if not settings.enable_email_validation:
            return True, None
        
        try:
            domain = email.split("@")[1]
            
            # Try to resolve domain
            dns.resolver.resolve(domain, "A")
            return True, None
        
        except dns.resolver.NXDOMAIN:
            return False, f"Domain does not exist: {domain}"
        except dns.resolver.NoAnswer:
            return False, f"No DNS records found for domain: {domain}"
        except dns.resolver.Timeout:
            return False, f"DNS lookup timeout for domain: {domain}"
        except Exception as e:
            self.logger.warning(f"DNS validation failed: {e}", email=email)
            # Don't block on DNS errors, just warn
            return True, None
    
    def validate_mx_records(self, email: str) -> tuple[bool, Optional[str]]:
        """
        Validate that email domain has MX (mail exchange) records.
        
        Args:
            email: Email address to validate.
            
        Returns:
            Tuple of (has_mx_records, error_message).
        """
        if not self.validate_format(email):
            return False, "Invalid email format"
        
        if not settings.enable_mx_record_check:
            return True, None
        
        try:
            domain = email.split("@")[1]
            
            # Check for MX records
            mx_records = dns.resolver.resolve(domain, "MX")
            
            if not mx_records:
                return False, f"No MX records found for domain: {domain}"
            
            self.logger.debug(
                f"Found {len(mx_records)} MX records",
                email=email,
                domain=domain
            )
            
            return True, None
        
        except dns.resolver.NXDOMAIN:
            return False, f"Domain does not exist: {email.split('@')[1]}"
        except dns.resolver.NoAnswer:
            return False, f"No MX records found for domain: {email.split('@')[1]}"
        except dns.resolver.Timeout:
            self.logger.warning(f"MX lookup timeout for {email}")
            # Don't block on timeout
            return True, None
        except Exception as e:
            self.logger.warning(f"MX validation failed: {e}", email=email)
            # Don't block on errors
            return True, None
    
    def validate_full(self, email: str) -> dict[str, bool | str | None]:
        """
        Run all validation checks on email.
        
        Args:
            email: Email address to validate.
            
        Returns:
            Dictionary with validation results:
            {
                "valid": bool,
                "format_valid": bool,
                "domain_valid": bool,
                "has_mx_records": bool,
                "errors": list[str],
            }
        """
        errors = []
        
        # Format check
        format_valid = self.validate_format(email)
        if not format_valid:
            errors.append("Invalid email format")
        
        # Domain check
        domain_valid = True
        if format_valid and settings.enable_email_validation:
            domain_valid, domain_error = self.validate_domain(email)
            if not domain_valid and domain_error:
                errors.append(domain_error)
        
        # MX check
        has_mx = True
        if format_valid and settings.enable_mx_record_check:
            has_mx, mx_error = self.validate_mx_records(email)
            if not has_mx and mx_error:
                errors.append(mx_error)
        
        # Overall validity
        valid = format_valid and domain_valid and has_mx
        
        return {
            "valid": valid,
            "format_valid": format_valid,
            "domain_valid": domain_valid,
            "has_mx_records": has_mx,
            "errors": errors,
        }
    
    def extract_domain(self, email: str) -> Optional[str]:
        """
        Extract domain from email address.
        
        Args:
            email: Email address.
            
        Returns:
            Domain name or None if invalid format.
        """
        if not self.validate_format(email):
            return None
        
        return email.split("@")[1].lower()
    
    def is_common_provider(self, email: str) -> bool:
        """
        Check if email is from a common provider (Gmail, Outlook, etc.).
        
        Args:
            email: Email address.
            
        Returns:
            True if from common provider.
        """
        domain = self.extract_domain(email)
        
        if not domain:
            return False
        
        common_providers = {
            "gmail.com",
            "yahoo.com",
            "outlook.com",
            "hotmail.com",
            "icloud.com",
            "protonmail.com",
            "mail.com",
        }
        
        return domain in common_providers
    
    def extract_emails_from_text(self, text: str) -> list[str]:
        """
        Extract all email addresses from text using regex.
        
        Useful as a fallback when LLM extraction fails.
        
        Args:
            text: Text to search for emails.
            
        Returns:
            List of found email addresses.
        """
        # More permissive regex for extraction
        pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
        
        emails = re.findall(pattern, text)
        
        # Deduplicate and lowercase
        unique_emails = list(dict.fromkeys(email.lower() for email in emails))
        
        # Filter out obvious false positives
        filtered = [
            email for email in unique_emails
            if not any(x in email for x in ["example", "domain", "email@"])
        ]
        
        self.logger.debug(f"Extracted {len(filtered)} emails from text")
        
        return filtered


# Global validator instance
email_validator = EmailValidator()


def validate_email(email: str) -> dict[str, bool | str | None]:
    """
    Validate email address (convenience function).
    
    Args:
        email: Email address to validate.
        
    Returns:
        Validation result dictionary.
    """
    return email_validator.validate_full(email)


def extract_emails_from_text(text: str) -> list[str]:
    """
    Extract email addresses from text (convenience function).
    
    Args:
        text: Text to search.
        
    Returns:
        List of email addresses.
    """
    return email_validator.extract_emails_from_text(text)


def is_email_valid_format(email: str) -> bool:
    """
    Quick format validation (convenience function).
    
    Args:
        email: Email address.
        
    Returns:
        True if format is valid.
    """
    return email_validator.validate_format(email)
