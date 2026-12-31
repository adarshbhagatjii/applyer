from datetime import datetime, timedelta
import secrets
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.db.models import GmailAccountModel, OAuthStateModel, UserModel
from app.db.session import get_db
from app.services.gmail_oauth import (
    GMAIL_SEND_SCOPE,
    GmailOAuthError,
    build_authorization_url,
    create_pkce_pair,
    decrypt_refresh_token,
    encrypt_refresh_token,
    exchange_authorization_code,
    revoke_google_token,
    verify_google_id_token,
)


router = APIRouter(prefix="/email", tags=["Email"])


class GmailCallbackRequest(BaseModel):
    state: str = Field(min_length=1, max_length=128)
    code: Optional[str] = Field(default=None, min_length=1)
    error: Optional[str] = Field(default=None, max_length=100)


@router.post("/connect")
async def connect_gmail(
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
):
    await db.execute(
        delete(OAuthStateModel).where(OAuthStateModel.expires_at <= datetime.utcnow())
    )
    state = secrets.token_urlsafe(32)
    verifier, challenge = create_pkce_pair()
    db.add(
        OAuthStateModel(
            state=state,
            user_id=user.id,
            code_verifier=verifier,
            expires_at=datetime.utcnow() + timedelta(minutes=10),
        )
    )
    try:
        authorization_url = build_authorization_url(state, challenge)
    except GmailOAuthError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    await db.commit()
    return {"authorization_url": authorization_url}


@router.post("/callback")
async def gmail_callback(
    payload: GmailCallbackRequest,
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
):
    result = await db.execute(
        select(OAuthStateModel).where(OAuthStateModel.state == payload.state)
    )
    oauth_state = result.scalar_one_or_none()
    if oauth_state is None:
        raise HTTPException(status_code=400, detail="Gmail authorization state is missing or expired.")
    if oauth_state.user_id != user.id:
        raise HTTPException(status_code=403, detail="Gmail authorization belongs to another user.")
    if oauth_state.expires_at <= datetime.utcnow():
        await db.delete(oauth_state)
        await db.commit()
        raise HTTPException(status_code=400, detail="Gmail authorization state is missing or expired.")

    consume_result = await db.execute(
        delete(OAuthStateModel)
        .where(
            OAuthStateModel.state == payload.state,
            OAuthStateModel.user_id == user.id,
            OAuthStateModel.expires_at > datetime.utcnow(),
        )
        .returning(OAuthStateModel.code_verifier)
    )
    verifier = consume_result.scalar_one_or_none()
    if verifier is None:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Gmail authorization state is missing or expired.")
    await db.commit()

    if payload.error:
        raise HTTPException(status_code=400, detail="Gmail authorization was denied.")
    if not payload.code:
        raise HTTPException(status_code=400, detail="Google authorization code is required.")

    try:
        token_data = await exchange_authorization_code(payload.code, verifier)
        granted_scopes = set(token_data.get("scope", "").split())
        if GMAIL_SEND_SCOPE not in granted_scopes:
            raise HTTPException(
                status_code=400,
                detail="Gmail send permission was not granted. Please connect Gmail again.",
            )
        identity = await verify_google_id_token(token_data.get("id_token", ""))
        if identity.get("nonce") != payload.state:
            raise HTTPException(status_code=400, detail="Google identity verification failed.")
        email = identity.get("email")
        if not email or identity.get("email_verified") is not True:
            raise HTTPException(status_code=400, detail="Google did not verify the Gmail address.")

        refresh_token = token_data.get("refresh_token")
        existing_result = await db.execute(
            select(GmailAccountModel).where(GmailAccountModel.user_id == user.id)
        )
        existing = existing_result.scalar_one_or_none()
        if not refresh_token and existing and existing.email.lower() == email.lower():
            refresh_token = decrypt_refresh_token(existing.encrypted_refresh_token)
        if not refresh_token:
            raise HTTPException(
                status_code=400,
                detail="Google did not return a refresh token. Please connect Gmail again.",
            )
        encrypted_refresh_token = encrypt_refresh_token(refresh_token)
    except HTTPException:
        raise
    except GmailOAuthError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail="Gmail authorization could not be completed. Please try again.",
        ) from error

    if existing is None:
        existing = GmailAccountModel(user_id=user.id, email=email, encrypted_refresh_token=encrypted_refresh_token)
        db.add(existing)
    else:
        existing.email = email
        existing.encrypted_refresh_token = encrypted_refresh_token
        existing.updated_at = datetime.utcnow()
    await db.commit()
    return {"connected": True, "email": email}


@router.get("/status")
async def gmail_status(
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
):
    result = await db.execute(
        select(GmailAccountModel).where(GmailAccountModel.user_id == user.id)
    )
    account = result.scalar_one_or_none()
    return {"connected": account is not None, "email": account.email if account else None}


@router.delete("/disconnect", status_code=status.HTTP_200_OK)
async def disconnect_gmail(
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
):
    result = await db.execute(
        select(GmailAccountModel).where(GmailAccountModel.user_id == user.id)
    )
    account = result.scalar_one_or_none()
    if account is None:
        return {"connected": False}
    try:
        refresh_token = decrypt_refresh_token(account.encrypted_refresh_token)
        await revoke_google_token(refresh_token)
    except GmailOAuthError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    await db.delete(account)
    await db.execute(delete(OAuthStateModel).where(OAuthStateModel.user_id == user.id))
    await db.commit()
    return {"connected": False}
