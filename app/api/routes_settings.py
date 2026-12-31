"""Authenticated per-user workflow and LLM settings."""

from typing import Literal, Optional

from fastapi import APIRouter, Body, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.config import settings
from app.db.models import GmailAccountModel, UserApiKeyModel, UserModel
from app.db.session import get_db
from app.services.user_settings import (
    get_or_create_user_settings,
    get_user_runtime_config,
    provider_default_model,
    provider_default_vision_model,
    save_user_api_key,
    use_runtime_config,
)
from app.utils.llm_factory import get_llm
from app.utils.logging import api_logger

Provider = Literal["groq", "openai", "anthropic", "google", "nvidia"]

router = APIRouter(prefix="/settings", tags=["Settings"])


class UserSettingsUpdate(BaseModel):
    dry_run: bool = True
    free_llm: bool = False
    rapid_ocr: bool = False
    llm_provider: Provider = "groq"
    model_name: Optional[str] = Field(default=None, max_length=255)
    vision_model_name: Optional[str] = Field(default=None, max_length=255)
    temperature: float = Field(default=0.2, ge=0, le=2)


class ApiKeyRequest(BaseModel):
    api_key: str = Field(min_length=1, max_length=4096)


class TestLlmRequest(BaseModel):
    llm_provider: Optional[Provider] = None
    model_name: Optional[str] = Field(default=None, max_length=255)
    temperature: Optional[float] = Field(default=None, ge=0, le=2)


def _validate_provider_temperature(provider: str, temperature: float) -> None:
    if provider in {"anthropic", "google"} and temperature > 1:
        raise HTTPException(
            status_code=422,
            detail=f"Temperature for {provider} must be between 0 and 1.",
        )


async def _settings_payload(db: AsyncSession, user_id: int) -> dict:
    row = await get_or_create_user_settings(db, user_id)
    saved_key = await db.scalar(
        select(UserApiKeyModel).where(
            UserApiKeyModel.user_id == user_id,
            UserApiKeyModel.provider == row.llm_provider,
        )
    )
    saved_keys = await db.scalars(
        select(UserApiKeyModel).where(UserApiKeyModel.user_id == user_id)
    )
    gmail_account = await db.scalar(
        select(GmailAccountModel).where(GmailAccountModel.user_id == user_id)
    )
    return {
        "dry_run": row.dry_run,
        "free_llm": row.free_llm,
        "rapid_ocr": row.rapid_ocr,
        "llm_provider": row.llm_provider,
        "model_name": row.model_name or provider_default_model(row.llm_provider),
        "vision_model_name": row.vision_model_name
        or provider_default_vision_model(row.llm_provider),
        "temperature": row.temperature,
        "api_key_saved": saved_key is not None,
        "api_key_last4": saved_key.key_last4 if saved_key else None,
        "saved_api_keys": {row.provider: row.key_last4 for row in saved_keys},
        "gmail_connected": gmail_account is not None,
        "allow_live_send": settings.allow_live_send,
        "effective_dry_run": row.dry_run or not settings.allow_live_send,
    }


@router.get("")
async def get_settings(
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
) -> dict:
    return await _settings_payload(db, user.id)


@router.put("")
async def update_settings(
    payload: UserSettingsUpdate,
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
) -> dict:
    _validate_provider_temperature(payload.llm_provider, payload.temperature)
    if payload.llm_provider != "groq" and not (payload.model_name or "").strip():
        raise HTTPException(
            status_code=422,
            detail=f"A model name is required for {payload.llm_provider}.",
        )
    if not payload.dry_run:
        gmail_account = await db.scalar(
            select(GmailAccountModel).where(GmailAccountModel.user_id == user.id)
        )
        if gmail_account is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Connect Gmail before turning off dry run.",
            )

    row = await get_or_create_user_settings(db, user.id)
    row.dry_run = payload.dry_run
    row.free_llm = payload.free_llm
    row.rapid_ocr = payload.rapid_ocr
    row.llm_provider = payload.llm_provider
    row.model_name = (payload.model_name or "").strip() or None
    row.vision_model_name = (payload.vision_model_name or "").strip() or None
    row.temperature = payload.temperature
    return await _settings_payload(db, user.id)


@router.put("/api-key")
async def put_api_key(
    payload: ApiKeyRequest,
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
) -> dict[str, str]:
    row = await get_or_create_user_settings(db, user.id)
    try:
        saved = await save_user_api_key(
            db, user.id, row.llm_provider, payload.api_key
        )
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return {"provider": saved.provider, "api_key_last4": saved.key_last4}


@router.delete("/api-key/{provider}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_api_key(
    provider: Provider,
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
) -> None:
    saved = await db.scalar(
        select(UserApiKeyModel).where(
            UserApiKeyModel.user_id == user.id,
            UserApiKeyModel.provider == provider,
        )
    )
    if saved is not None:
        await db.delete(saved)


@router.post("/test-llm")
async def test_llm(
    payload: Optional[TestLlmRequest] = Body(default=None),
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
    request_api_key: Optional[str] = Header(default=None, alias="X-LLM-API-Key"),
) -> dict[str, str | bool]:
    runtime = None
    try:
        runtime = await get_user_runtime_config(
            db,
            user.id,
            request_api_key,
            provider_override=payload.llm_provider if payload else None,
            model_name_override=payload.model_name if payload else None,
            temperature_override=payload.temperature if payload else None,
        )
        _validate_provider_temperature(runtime.provider, runtime.temperature)
        if runtime.provider != "groq" and not runtime.model_name:
            raise ValueError(f"A model name is required for {runtime.provider}.")
        if not runtime.api_key:
            raise ValueError(f"An API key is required for {runtime.provider}.")
        with use_runtime_config(runtime):
            test_max_tokens = 64 if runtime.provider == "nvidia" else 8
            await get_llm("text", max_tokens=test_max_tokens).ainvoke("Reply with OK.")
    except HTTPException:
        raise
    except ValueError as error:
        api_logger.warning(
            "LLM connection test validation failed",
            provider=runtime.provider if runtime else None,
            model=runtime.model_name if runtime else None,
            error=str(error),
        )
        raise HTTPException(status_code=400, detail=str(error)) from None
    except Exception as error:
        api_logger.warning(
            "LLM connection test failed",
            provider=runtime.provider if runtime else None,
            model=runtime.model_name if runtime else None,
            error_type=type(error).__name__,
        )
        raise HTTPException(
            status_code=400,
            detail="Connection failed. Check the provider, API key, model name, and network.",
        ) from None
    return {"valid": True, "message": "LLM connection successful."}
