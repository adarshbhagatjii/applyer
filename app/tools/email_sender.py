"""
Email sender tool.

Sends emails via SMTP or Gmail API with retry logic and rate limiting.
LangChain @tool decorator for use in graph nodes.
"""

import asyncio
import base64
from datetime import datetime
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Optional

import aiosmtplib
from langchain_core.tools import tool
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings
from app.schemas.email import EmailAttachment, EmailSendResult, EmailToSend
from app.utils.logging import tool_logger


class EmailSender:
    """
    Email sending with SMTP and Gmail API support.
    
    Features:
    - SMTP with STARTTLS (Gmail App Password support)
    - Gmail API with OAuth (future enhancement)
    - Retry with exponential backoff
    - Dry-run mode
    - Rate limiting integration
    - Attachment support
    """
    
    def __init__(self):
        """Initialize email sender."""
        self.logger = tool_logger
    
    @retry(
        retry=retry_if_exception_type((aiosmtplib.SMTPException, ConnectionError)),
        stop=stop_after_attempt(settings.max_retry_attempts),
        wait=wait_exponential(
            multiplier=settings.retry_backoff_seconds,
            min=1,
            max=30
        ),
        reraise=True,
    )
    async def send_smtp(self, email: EmailToSend) -> EmailSendResult:
        """
        Send email via SMTP with retry logic.
        
        Args:
            email: Email to send.
            
        Returns:
            Send result.
        """
        # Dry run mode
        if settings.dry_run:
            self.logger.info(
                "DRY RUN: Would send email",
                to=email.to_email,
                subject=email.subject
            )
            return EmailSendResult(
                success=True,
                message_id=f"dry-run-{datetime.utcnow().timestamp()}",
                sent_at=datetime.utcnow(),
                dry_run=True,
            )
        
        try:
            # Create message
            message = self._create_mime_message(email)
            
            # Connect and send
            async with aiosmtplib.SMTP(
                hostname=settings.smtp_host,
                port=settings.smtp_port,
                timeout=settings.email_send_timeout_seconds,
            ) as smtp:
                # Start TLS
                await smtp.starttls()
                
                # Login
                await smtp.login(
                    settings.smtp_username,
                    settings.smtp_app_password
                )
                
                # Send
                response = await smtp.send_message(message)
                
                self.logger.info(
                    "Email sent successfully",
                    to=email.to_email,
                    subject=email.subject,
                    response=response
                )
                
                return EmailSendResult(
                    success=True,
                    message_id=message.get("Message-ID"),
                    sent_at=datetime.utcnow(),
                    dry_run=False,
                    smtp_response=str(response),
                )
        
        except aiosmtplib.SMTPException as e:
            self.logger.error(
                f"SMTP error: {e}",
                to=email.to_email,
                subject=email.subject
            )
            return EmailSendResult(
                success=False,
                sent_at=None,
                dry_run=False,
                error_message=f"SMTP error: {str(e)}",
                smtp_response=str(e),
            )
        
        except Exception as e:
            self.logger.error(
                f"Failed to send email: {e}",
                to=email.to_email,
                subject=email.subject
            )
            return EmailSendResult(
                success=False,
                sent_at=None,
                dry_run=False,
                error_message=str(e),
            )
    
    def _create_mime_message(self, email: EmailToSend) -> MIMEMultipart:
        """
        Create MIME message with attachments.
        
        Args:
            email: Email data.
            
        Returns:
            MIME message ready to send.
        """
        # Create message
        if email.body_format == "html":
            message = MIMEMultipart("alternative")
        else:
            message = MIMEMultipart()
        
        # Headers
        message["From"] = f"{settings.from_name} <{settings.from_email}>"
        message["To"] = email.to_email
        message["Subject"] = email.subject
        
        if email.cc:
            message["Cc"] = ", ".join(email.cc)
        
        if email.reply_to:
            message["Reply-To"] = email.reply_to
        
        # Body
        if email.body_format == "html":
            # Add both plain and HTML versions
            text_part = MIMEText(email.body, "plain")
            html_part = MIMEText(email.body, "html")
            message.attach(text_part)
            message.attach(html_part)
        else:
            text_part = MIMEText(email.body, "plain")
            message.attach(text_part)
        
        # Attachments
        for attachment in email.attachments:
            self._attach_file(message, attachment)
        
        return message
    
    def _attach_file(
        self,
        message: MIMEMultipart,
        attachment: EmailAttachment
    ) -> None:
        """
        Attach file to MIME message.
        
        Args:
            message: MIME message.
            attachment: Attachment metadata.
        """
        file_path = Path(attachment.file_path)
        
        if not file_path.exists():
            self.logger.warning(f"Attachment not found: {file_path}")
            return
        
        try:
            with open(file_path, "rb") as f:
                file_data = f.read()
            
            part = MIMEApplication(file_data, Name=attachment.filename)
            part["Content-Disposition"] = f'attachment; filename="{attachment.filename}"'
            part["Content-Type"] = attachment.content_type
            
            message.attach(part)
            
            self.logger.debug(f"Attached file: {attachment.filename}")
        
        except Exception as e:
            self.logger.error(f"Failed to attach file: {e}", file=attachment.filename)
    
    async def send_gmail_api(self, email: EmailToSend) -> EmailSendResult:
        """
        Send email via Gmail API (OAuth).
        
        This is a more secure alternative to SMTP with App Passwords.
        Requires OAuth credentials and token management.
        
        Args:
            email: Email to send.
            
        Returns:
            Send result.
            
        Note:
            Currently returns a placeholder. Full Gmail API implementation
            requires google-auth and google-api-python-client setup with
            OAuth flow for token generation.
        """
        # TODO: Implement Gmail API sending
        # 1. Load credentials from settings.gmail_credentials_path
        # 2. Build service with credentials
        # 3. Create message
        # 4. Send via service.users().messages().send()
        
        self.logger.warning("Gmail API not fully implemented, falling back to SMTP")
        return await self.send_smtp(email)
    
    async def send(self, email: EmailToSend) -> EmailSendResult:
        """
        Send email using configured method (SMTP or Gmail API).
        
        Args:
            email: Email to send.
            
        Returns:
            Send result.
        """
        if settings.use_gmail_api:
            return await self.send_gmail_api(email)
        else:
            return await self.send_smtp(email)


# Global sender instance
email_sender = EmailSender()


@tool
async def send_email(
    to_email: str,
    subject: str,
    body: str,
    attachments: Optional[list[dict]] = None,
    cc: Optional[list[str]] = None,
    bcc: Optional[list[str]] = None,
) -> dict:
    """
    Send an email with optional attachments.
    
    This is a LangChain tool that can be used in LangGraph nodes.
    
    IMPORTANT SAFETY RULES:
    - Human approval is MANDATORY by default (AUTO_SEND=false)
    - DRY_RUN mode is enabled by default to prevent accidental sends
    - Rate limiting is enforced (default: 20 emails/day)
    - Never send without explicit user approval through the approval endpoint
    
    Args:
        to_email: Recipient email address.
        subject: Email subject line.
        body: Email body content (plain text).
        attachments: List of attachment dicts with keys: filename, file_path, content_type.
        cc: CC recipients.
        bcc: BCC recipients.
    
    Returns:
        Dictionary with send result:
        {
            "success": bool,
            "message_id": str (if successful),
            "sent_at": datetime,
            "dry_run": bool,
            "error_message": str (if failed),
        }
    """
    tool_logger.info(
        "send_email tool called",
        to=to_email,
        subject=subject,
        dry_run=settings.dry_run
    )
    
    # Parse attachments
    attachment_objects = []
    if attachments:
        for att in attachments:
            attachment_objects.append(
                EmailAttachment(
                    filename=att.get("filename", "attachment"),
                    file_path=att.get("file_path", ""),
                    content_type=att.get("content_type", "application/octet-stream"),
                    size_bytes=att.get("size_bytes", 0),
                )
            )
    
    # Create email object
    email = EmailToSend(
        to_email=to_email,
        subject=subject,
        body=body,
        body_format="plain",
        attachments=attachment_objects,
        cc=cc or [],
        bcc=bcc or [],
    )
    
    # Send
    result = await email_sender.send(email)
    
    return result.model_dump()


async def send_email_direct(email: EmailToSend) -> EmailSendResult:
    """
    Send email directly (not as a tool).
    
    Args:
        email: Complete email object.
        
    Returns:
        Send result.
    """
    return await email_sender.send(email)


def validate_email_config() -> dict[str, bool | str]:
    """
    Validate email configuration.
    
    Returns:
        Dictionary with validation results.
    """
    errors = []
    
    if not settings.use_gmail_api:
        # SMTP validation
        if not settings.smtp_username:
            errors.append("SMTP_USERNAME not configured")
        if not settings.smtp_app_password:
            errors.append("SMTP_APP_PASSWORD not configured")
        if not settings.from_email:
            errors.append("FROM_EMAIL not configured")
    else:
        # Gmail API validation
        if not settings.gmail_credentials_path.exists():
            errors.append(
                f"Gmail credentials not found: {settings.gmail_credentials_path}"
            )
    
    return {
        "valid": len(errors) == 0,
        "method": "gmail_api" if settings.use_gmail_api else "smtp",
        "dry_run": settings.dry_run,
        "auto_send": settings.auto_send,
        "errors": errors,
        "message": "Email configuration valid" if not errors else "; ".join(errors),
    }
