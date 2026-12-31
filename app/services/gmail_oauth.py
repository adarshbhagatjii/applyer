import asyncio
import base64
import hashlib
import secrets

from urllib.parse import urlencode

import httpx
from cryptography.fernet import Fernet, InvalidToken
from google.auth.transport.requests import Request
from google.oauth2 import id_token

from app.config import settings
from app.schemas.email import EmailToSend
from app.tools.email_sender import email_sender


GMAIL_SEND_SCOPE = "https://www.googleapis.com/auth/gmail.send"
OAUTH_SCOPES = (
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    GMAIL_SEND_SCOPE,
)
GOOGLE_AUTHORIZATION_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_REVOKE_URL = "https://oauth2.googleapis.com/revoke"
GMAIL_SEND_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"


class GmailOAuthError(Exception):
    """Raised for safe, user-presentable Gmail OAuth or send errors."""


class GmailReconnectError(GmailOAuthError):
    """Raised when a user's Google grant can no longer be used."""


def require_oauth_settings() -> tuple[str, str, str]:
    if not settings.google_client_id or not settings.google_client_secret:
        raise GmailOAuthError("Gmail connection is not configured.")
    if not settings.token_encryption_key:
        raise GmailOAuthError("Gmail connection is not configured.")
    get_fernet()
    return (
        settings.google_client_id,
        settings.google_client_secret,
        settings.google_redirect_uri,
    )


def get_fernet() -> Fernet:
    if not settings.token_encryption_key:
        raise GmailOAuthError("Gmail connection is not configured.")
    try:
        return Fernet(settings.token_encryption_key.encode())
    except (ValueError, TypeError) as error:
        raise GmailOAuthError("Gmail connection is not configured.") from error


def encrypt_refresh_token(token: str) -> str:
    return get_fernet().encrypt(token.encode()).decode()


def decrypt_refresh_token(token: str) -> str:
    try:
        return get_fernet().decrypt(token.encode()).decode()
    except (InvalidToken, ValueError, TypeError) as error:
        raise GmailReconnectError("Reconnect Gmail to send this application.") from error


def create_pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()
    ).rstrip(b"=").decode()
    return verifier, challenge


def build_authorization_url(state: str, code_challenge: str) -> str:
    client_id, _, redirect_uri = require_oauth_settings()
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(OAUTH_SCOPES),
        "state": state,
        "nonce": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
        "access_type": "offline",
        "prompt": "consent",
        "include_granted_scopes": "false",
    }
    return f"{GOOGLE_AUTHORIZATION_URL}?{urlencode(params)}"


async def exchange_authorization_code(code: str, code_verifier: str) -> dict:
    client_id, client_secret, redirect_uri = require_oauth_settings()
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "code": code,
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "redirect_uri": redirect_uri,
                    "grant_type": "authorization_code",
                    "code_verifier": code_verifier,
                },
            )
    except httpx.HTTPError as error:
        raise GmailOAuthError("Google authorization could not be reached. Please retry.") from error
    if response.is_error:
        raise GmailOAuthError("Google authorization failed. Please reconnect Gmail.")
    return response.json()


async def verify_google_id_token(token: str) -> dict:
    client_id, _, _ = require_oauth_settings()
    try:
        return await asyncio.to_thread(
            id_token.verify_oauth2_token,
            token,
            Request(),
            client_id,
        )
    except Exception as error:
        raise GmailOAuthError("Google identity verification failed. Please reconnect Gmail.") from error


async def revoke_google_token(refresh_token: str) -> None:
    client_id, client_secret, _ = require_oauth_settings()
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                GOOGLE_REVOKE_URL,
                data={
                    "token": refresh_token,
                    "client_id": client_id,
                    "client_secret": client_secret,
                },
            )
    except httpx.HTTPError as error:
        raise GmailOAuthError("Google could not revoke the Gmail connection. Please retry.") from error
    if response.is_error:
        raise GmailOAuthError("Google could not revoke the Gmail connection. Please retry.")


async def send_gmail(email: EmailToSend, refresh_token: str, from_email: str) -> str:
    client_id, client_secret, _ = require_oauth_settings()
    try:
        async with httpx.AsyncClient(timeout=settings.email_send_timeout_seconds) as client:
            token_response = await client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                },
            )
            if token_response.status_code == 400:
                raise GmailReconnectError("Reconnect Gmail to send this application.")
            if token_response.is_error:
                raise GmailOAuthError("Gmail could not authorize this email. Please retry.")

            access_token = token_response.json().get("access_token")
            if not access_token:
                raise GmailOAuthError("Gmail could not authorize this email. Please retry.")

            message = email_sender._create_mime_message(
                email,
                from_email=from_email,
                from_name="",
            )
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).rstrip(b"=").decode()
            response = await client.post(
                GMAIL_SEND_URL,
                headers={"Authorization": f"Bearer {access_token}"},
                json={"raw": raw_message},
            )
    except httpx.HTTPError as error:
        raise GmailOAuthError("Gmail could not send this email. Please retry.") from error
    if response.status_code == 401:
        raise GmailReconnectError("Reconnect Gmail to send this application.")
    if response.is_error:
        raise GmailOAuthError("Gmail could not send this email. Please retry.")
    try:
        message_id = response.json().get("id")
    except ValueError as error:
        raise GmailOAuthError("Gmail returned an invalid send response. Please retry.") from error
    if not message_id:
        raise GmailOAuthError("Gmail returned an invalid send response. Please retry.")
    return message_id
