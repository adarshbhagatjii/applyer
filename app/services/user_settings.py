"""Per-user LLM and workflow settings."""

from contextlib import contextmanager
from contextvars import ContextVar, Token
from dataclasses import dataclass
from datetime import datetime
from typing import Iterator, Literal

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import UserApiKeyModel, UserSettingsModel

Provider = Literal["groq", "openai", "anthropic", "google", "nvidia"]


@dataclass(frozen=True)
class UserRuntimeConfig:
    user_id: int | None
    provider: str
    api_key: str | None
    model_name: str | None
    vision_model_name: str | None
    temperature: float
    free_llm: bool
    rapid_ocr: bool
    dry_run: bool

    @property
    def effective_dry_run(self) -> bool:
        return self.dry_run or not settings.allow_live_send


_runtime_config: ContextVar[UserRuntimeConfig | None] = ContextVar(
    "user_runtime_config", default=None
)


def current_runtime_config() -> UserRuntimeConfig:
    config = _runtime_config.get()
    if config is not None:
        return config
    return UserRuntimeConfig(
        user_id=None,
        provider=settings.llm_provider,
        api_key=settings.groq_api_key
        if settings.llm_provider == "groq"
        else None,
        model_name={
            "openai": settings.openai_model,
            "anthropic": settings.anthropic_model,
            "google": settings.google_model,
            "groq": settings.groq_model,
            "nvidia": settings.nvidia_model,
        }.get(settings.llm_provider),
        vision_model_name={
            "openai": settings.openai_vision_model,
            "anthropic": settings.anthropic_vision_model,
            "google": settings.google_vision_model,
            "groq": settings.groq_vision_model,
            "nvidia": settings.nvidia_vision_model,
        }.get(settings.llm_provider),
        temperature=0.2,
        free_llm=settings.free_llm,
        rapid_ocr=settings.rapid_ocr_enabled,
        dry_run=settings.dry_run,
    )


def has_runtime_config() -> bool:
    return _runtime_config.get() is not None


@contextmanager
def use_runtime_config(config: UserRuntimeConfig) -> Iterator[None]:
    token: Token[UserRuntimeConfig | None] = _runtime_config.set(config)
    try:
        yield
    finally:
        _runtime_config.reset(token)


def _fernet() -> Fernet:
    if not settings.token_encryption_key:
        raise RuntimeError("API key encryption is unavailable; configure TOKEN_ENCRYPTION_KEY.")
    try:
        return Fernet(settings.token_encryption_key.encode())
    except (ValueError, TypeError) as error:
        raise RuntimeError("API key encryption is unavailable; check TOKEN_ENCRYPTION_KEY.") from error


def encrypt_api_key(api_key: str) -> str:
    return _fernet().encrypt(api_key.encode()).decode()


def decrypt_api_key(encrypted_key: str) -> str:
    try:
        return _fernet().decrypt(encrypted_key.encode()).decode()
    except (InvalidToken, UnicodeDecodeError, ValueError) as error:
        raise RuntimeError("The saved API key cannot be decrypted; replace it in Settings.") from error


def provider_default_model(provider: str) -> str | None:
    if provider == "groq":
        return settings.groq_model
    return None


def provider_default_vision_model(provider: str) -> str | None:
    if provider == "groq":
        return settings.groq_vision_model
    return None


async def get_or_create_user_settings(
    db: AsyncSession, user_id: int
) -> UserSettingsModel:
    row = await db.get(UserSettingsModel, user_id)
    if row is None:
        row = UserSettingsModel(user_id=user_id)
        db.add(row)
        await db.flush()
    return row


async def get_user_runtime_config(
    db: AsyncSession,
    user_id: int,
    request_api_key: str | None = None,
    *,
    load_api_key: bool = True,
    provider_override: str | None = None,
    model_name_override: str | None = None,
    temperature_override: float | None = None,
) -> UserRuntimeConfig:
    row = await get_or_create_user_settings(db, user_id)
    provider = provider_override or row.llm_provider
    if provider_override is not None and provider_override != row.llm_provider:
        model_name = (
            (model_name_override or "").strip()
            or provider_default_model(provider)
        )
    elif model_name_override is not None:
        model_name = model_name_override.strip() or provider_default_model(provider)
    else:
        model_name = row.model_name or provider_default_model(provider)
    temperature = (
        temperature_override if temperature_override is not None else row.temperature
    )
    api_key = request_api_key.strip() if request_api_key and request_api_key.strip() else None
    if api_key is None and load_api_key:
        saved = await db.scalar(
            select(UserApiKeyModel).where(
                UserApiKeyModel.user_id == user_id,
                UserApiKeyModel.provider == provider,
            )
        )
        if saved is not None:
            api_key = decrypt_api_key(saved.encrypted_key)
    if api_key is None and load_api_key and provider == "groq":
        api_key = settings.groq_api_key
    return UserRuntimeConfig(
        user_id=user_id,
        provider=provider,
        api_key=api_key,
        model_name=model_name,
        vision_model_name=row.vision_model_name
        or provider_default_vision_model(provider)
        if provider == row.llm_provider
        else provider_default_vision_model(provider),
        temperature=temperature,
        free_llm=row.free_llm,
        rapid_ocr=row.rapid_ocr,
        dry_run=row.dry_run,
    )


async def save_user_api_key(
    db: AsyncSession,
    user_id: int,
    provider: str,
    api_key: str,
) -> UserApiKeyModel:
    key = api_key.strip()
    if not key:
        raise ValueError("API key cannot be empty.")
    row = await db.scalar(
        select(UserApiKeyModel).where(
            UserApiKeyModel.user_id == user_id,
            UserApiKeyModel.provider == provider,
        )
    )
    if row is None:
        row = UserApiKeyModel(user_id=user_id, provider=provider)
        db.add(row)
    row.encrypted_key = encrypt_api_key(key)
    row.key_last4 = key[-4:]
    row.updated_at = datetime.utcnow()
    await db.flush()
    return row
