"""Email sender helpers for dry runs and MIME construction."""

from datetime import datetime
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Optional

from langchain_core.tools import tool

from app.config import settings
from app.schemas.email import EmailAttachment, EmailSendResult, EmailToSend
from app.utils.logging import tool_logger
from app.services.user_settings import current_runtime_config


class EmailSender:
    """
    Dry-run logging and MIME message construction.
    
    Features:
    - Dry-run logging
    - Attachment support
    """
    
    def __init__(self):
        """Initialize email sender."""
        self.logger = tool_logger
    
    async def send_dry_run(self, email: EmailToSend) -> EmailSendResult:
        """
        Return a dry-run result; server-wide SMTP sending is disabled.
        
        Args:
            email: Email to send.
            
        Returns:
            Send result.
        """
        if not current_runtime_config().effective_dry_run:
            raise RuntimeError(
                "Server-wide SMTP sending is disabled; connect the user's Gmail account."
            )
        self.logger.info(
            "DRY RUN: Would send email",
            to=email.to_email,
            subject=email.subject,
        )
        return EmailSendResult(
            success=True,
            message_id=f"dry-run-{datetime.utcnow().timestamp()}",
            sent_at=datetime.utcnow(),
            dry_run=True,
        )
    
    def _create_mime_message(
        self,
        email: EmailToSend,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
    ) -> MIMEMultipart:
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
        sender_email = from_email or ""
        sender_name = from_name or ""
        message["From"] = (
            f"{sender_name} <{sender_email}>"
            if sender_name and sender_email
            else sender_email or ""
        )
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
    
    async def send(self, email: EmailToSend) -> EmailSendResult:
        """
        Send a dry-run email or reject calls without an authenticated user grant.
        
        Args:
            email: Email to send.
            
        Returns:
            Send result.
        """
        if current_runtime_config().effective_dry_run:
            return await self.send_dry_run(email)
        raise RuntimeError(
            "Live email sending requires the authenticated user's Gmail connection."
        )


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
        dry_run=current_runtime_config().effective_dry_run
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
    try:
        settings.validate_email_config()
    except ValueError as error:
        errors.append(str(error))
    
    return {
        "valid": len(errors) == 0,
        "method": "dry_run" if current_runtime_config().effective_dry_run else "gmail_user",
        "dry_run": current_runtime_config().effective_dry_run,
        "auto_send": settings.auto_send,
        "errors": errors,
        "message": "Email configuration valid" if not errors else "; ".join(errors),
    }
