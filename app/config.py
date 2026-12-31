"""
Configuration management using pydantic-settings.

All configuration is loaded from environment variables or .env file.
Never hardcode credentials or sensitive values.
"""

from pathlib import Path
from typing import Literal, Optional

from cryptography.fernet import Fernet
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ----- Application Metadata -----
    app_name: str = Field(default="AI Job Applier", description="Application name")
    app_version: str = Field(default="1.0.0", description="Application version")
    debug: bool = Field(default=False, description="Debug mode")
    log_level: str = Field(default="INFO", description="Logging level")

    # ----- LLM Provider Configuration -----
    llm_provider: Literal["openai", "anthropic", "google", "groq", "nvidia"] = Field(
        default="groq",
        description="LLM provider to use"
    )
    free_llm: bool = Field(
        default=False,
        description="Use the low-usage two-call application workflow",
    )
    rapid_ocr_enabled: bool = Field(
        default=False,
        description="Use local RapidOCR to read text from uploaded job screenshots",
    )

    # OpenAI
    openai_api_key: Optional[str] = Field(default=None, description="OpenAI API key")
    openai_model: str = Field(
        default="gpt-4-turbo-preview",
        description="OpenAI text model"
    )
    openai_vision_model: str = Field(
        default="gpt-4-vision-preview",
        description="OpenAI vision model"
    )
    openai_temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="OpenAI temperature"
    )

    # Anthropic
    anthropic_api_key: Optional[str] = Field(
        default=None,
        description="Anthropic API key"
    )
    anthropic_model: str = Field(
        default="claude-3-sonnet-20240229",
        description="Anthropic text model"
    )
    anthropic_vision_model: str = Field(
        default="claude-3-sonnet-20240229",
        description="Anthropic vision model"
    )
    anthropic_temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Anthropic temperature"
    )

    # Google/Gemini
    google_client_id: Optional[str] = Field(default=None, description="Google OAuth client ID")
    google_client_secret: Optional[str] = Field(default=None, description="Google OAuth client secret")
    google_redirect_uri: str = Field(
        default="http://localhost:3000/oauth/gmail",
        description="Google OAuth redirect URI",
    )
    token_encryption_key: Optional[str] = Field(
        default=None,
        description="Fernet key used to encrypt stored OAuth refresh tokens",
    )
    google_api_key: Optional[str] = Field(default=None, description="Google API key")
    google_model: str = Field(default="gemini-pro", description="Google text model")
    google_vision_model: str = Field(
        default="gemini-pro-vision",
        description="Google vision model"
    )
    google_temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Google temperature"
    )

    # Groq
    groq_api_key: Optional[str] = Field(default=None, description="Groq API key")
    groq_model: str = Field(
        default="mixtral-8x7b-32768",
        description="Groq text model"
    )
    groq_vision_model: str = Field(
        default="llama-3.2-90b-vision-preview",
        description="Groq vision model"
    )
    groq_temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Groq temperature"
    )

    # NVIDIA
    nvidia_api_key: Optional[str] = Field(
        default=None,
        description="NVIDIA API key"
    )
    nvidia_model: str = Field(
        default="nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
        description="NVIDIA text model"
    )
    nvidia_vision_model: str = Field(
        default="nvidia/nemotron-3.5-super-vl-120b-a12b",
        description="NVIDIA vision model"
    )
    nvidia_temperature: float = Field(
        default=0.3,
        ge=0.0,
        le=2.0,
        description="NVIDIA temperature"
    )
    jwt_secret: str = Field(
        default="change-this-development-secret",
        description="JWT signing secret",
    )
    jwt_access_token_minutes: int = Field(
        default=60 * 24,
        ge=5,
        description="Bearer token lifetime in minutes",
    )
    groq_rpm: int = Field(default=10, ge=1, description="Groq requests per minute")
    groq_tpm: int = Field(default=8000, ge=1, description="Groq tokens per minute")
    groq_rpd: int = Field(default=100, ge=1, description="Groq requests per day")
    groq_tpd: int = Field(default=200000, ge=1, description="Groq tokens per day")

    # ----- Safety Settings -----
    dry_run: bool = Field(
        default=True,
        description="If True, emails are logged but not sent"
    )
    auto_send: bool = Field(
        default=False,
        description="WARNING: Auto-send without human approval is risky!"
    )
    allow_live_send: bool = Field(
        default=False,
        description="Allow users to disable dry-run mode after Gmail is connected",
    )
    max_emails_per_day: int = Field(
        default=20,
        ge=1,
        description="Maximum emails to send per day"
    )
    min_evaluation_score: float = Field(
        default=8.0,
        ge=1.0,
        le=10.0,
        description="Minimum evaluator score to allow sending"
    )
    max_correction_iterations: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Max correction loops before human review"
    )

    # ----- Database Configuration -----
    database_url: str = Field(
        default="postgresql+asyncpg://applyer:change-me@localhost:5432/applyer",
        description="SQLAlchemy database URL"
    )
    langgraph_checkpoint_db: str = Field(
        default="checkpoints.db",
        description="LangGraph checkpoint database path"
    )

    # ----- CORS Configuration -----
    cors_origins: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000", "http://10.10.28.37:3000/", "http://10.0.28.69:3000/"],
        description="Allowed CORS origins"
    )

    # ----- Resume Storage -----
    resume_upload_dir: Path = Field(
        default=Path("./data/resumes"),
        description="Directory for uploaded resumes"
    )
    max_resume_size_mb: int = Field(
        default=5,
        ge=1,
        le=50,
        description="Maximum resume file size in MB"
    )

    # ----- Feature Flags -----
    enable_duplicate_check: bool = Field(
        default=True,
        description="Check for duplicate applications"
    )
    enable_email_validation: bool = Field(
        default=True,
        description="Validate email addresses"
    )
    enable_mx_record_check: bool = Field(
        default=True,
        description="Check MX records for email domains"
    )

    # ----- Timeouts and Retries -----
    llm_timeout_seconds: int = Field(
        default=60,
        ge=10,
        description="LLM request timeout"
    )
    email_send_timeout_seconds: int = Field(
        default=30,
        ge=5,
        description="Email send timeout"
    )
    max_retry_attempts: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum retry attempts"
    )
    retry_backoff_seconds: int = Field(
        default=2,
        ge=1,
        description="Retry backoff base seconds"
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins from comma-separated string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    @field_validator("resume_upload_dir", mode="before")
    @classmethod
    def ensure_resume_dir(cls, v):
        """Ensure resume directory exists."""
        path = Path(v)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def validate_provider_config(self) -> None:
        """
        Validate that the selected LLM provider has required credentials.
        
        Raises:
            ValueError: If required credentials are missing.
        """
        if self.llm_provider == "openai" and not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
        elif self.llm_provider == "anthropic" and not self.anthropic_api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY is required when LLM_PROVIDER=anthropic"
            )
        elif self.llm_provider == "google" and not self.google_api_key:
            raise ValueError("GOOGLE_API_KEY is required when LLM_PROVIDER=google")
        elif self.llm_provider == "groq" and not self.groq_api_key:
            raise ValueError("GROQ_API_KEY is required when LLM_PROVIDER=groq")
        elif self.llm_provider == "nvidia" and not self.nvidia_api_key:
            raise ValueError("NVIDIA_API_KEY is required when LLM_PROVIDER=nvidia")

    def validate_email_config(self) -> None:
        """
        Validate email configuration.
        
        Raises:
            ValueError: If required email settings are missing.
        """
        if self.dry_run:
            return
        if not self.google_client_id:
            raise ValueError("GOOGLE_CLIENT_ID is required for live email sending")
        if not self.google_client_secret:
            raise ValueError("GOOGLE_CLIENT_SECRET is required for live email sending")
        if not self.token_encryption_key:
            raise ValueError("TOKEN_ENCRYPTION_KEY is required for live email sending")
        try:
            Fernet(self.token_encryption_key.encode())
        except (ValueError, TypeError) as error:
            raise ValueError("TOKEN_ENCRYPTION_KEY must be a valid Fernet key") from error

    @property
    def max_resume_size_bytes(self) -> int:
        """Convert max resume size from MB to bytes."""
        return self.max_resume_size_mb * 1024 * 1024


# Global settings instance
settings = Settings()

# Validate configuration on import (fail fast)
try:
    settings.validate_provider_config()
except ValueError as e:
    # Don't fail on import during testing or when config is incomplete
    # Let the app handle validation at runtime
    pass
