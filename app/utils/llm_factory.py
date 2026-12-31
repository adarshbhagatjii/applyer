"""
LLM factory for provider-agnostic model instantiation.

Supports OpenAI, Anthropic, Google, Groq, and NVIDIA with configurable switching.
"""

from typing import Literal

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langchain_openai import ChatOpenAI

from app.config import settings
from app.services.user_settings import current_runtime_config, has_runtime_config


def get_llm(
    model_type: Literal["text", "vision"] = "text",
    temperature: float | None = None,
    streaming: bool = False,
    max_tokens: int | None = None,
    reasoning_effort: str | None = None,
) -> BaseChatModel:
    """
    Get LLM instance based on configured provider.
    
    This factory function allows easy switching between OpenAI, Anthropic,
    Google, Groq, and NVIDIA providers via environment configuration.
    
    Args:
        model_type: Whether to use text or vision model.
        temperature: Override default temperature.
        streaming: Enable streaming responses.
        
    Returns:
        Configured LLM instance.
        
    Raises:
        ValueError: If provider configuration is invalid.
    """
    runtime = current_runtime_config()
    provider = runtime.provider
    configured_temperature = (
        runtime.temperature if has_runtime_config() else temperature
    )
    model_name = (
        runtime.vision_model_name or runtime.model_name
        if model_type == "vision"
        else runtime.model_name
    )
    api_key = runtime.api_key
    if not api_key:
        raise ValueError(f"An API key is required for the selected {provider} provider.")
    if not model_name:
        raise ValueError(f"A model name is required for the selected {provider} provider.")

    if provider == "openai":
        return ChatOpenAI(
            model=model_name,
            temperature=configured_temperature,
            api_key=api_key,
            streaming=streaming,
            timeout=settings.llm_timeout_seconds,
            max_retries=settings.max_retry_attempts,
        )
    elif provider == "anthropic":
        return ChatAnthropic(
            model=model_name,
            temperature=configured_temperature,
            anthropic_api_key=api_key,
            streaming=streaming,
            timeout=settings.llm_timeout_seconds,
            max_retries=settings.max_retry_attempts,
        )
    elif provider == "google":
        return ChatGoogleGenerativeAI(
            model=model_name,
            temperature=configured_temperature,
            google_api_key=api_key,
            streaming=streaming,
            timeout=settings.llm_timeout_seconds,
            max_retries=settings.max_retry_attempts,
        )
    elif provider == "groq":
        return ChatGroq(
            model=model_name,
            temperature=configured_temperature,
            groq_api_key=api_key,
            streaming=streaming,
            timeout=settings.llm_timeout_seconds,
            max_retries=0,
            max_tokens=max_tokens,
            reasoning_effort=reasoning_effort,
        )
    elif provider == "nvidia":
        nvidia_kwargs: dict = {
            "model": model_name,
            "api_key": api_key,
            "temperature": configured_temperature,
            "timeout": max(settings.llm_timeout_seconds, 180),
            "disable_streaming": not streaming,
        }
        if max_tokens is not None:
            # Reasoning models count thinking tokens inside max_completion_tokens.
            nvidia_kwargs["max_completion_tokens"] = (
                max(max_tokens, 8192) if max_tokens >= 256 else max_tokens
            )
        return ChatNVIDIA(**nvidia_kwargs)
    else:
        raise ValueError(
            f"Unknown LLM provider: {provider}. "
            f"Must be 'openai', 'anthropic', 'google', 'groq', or 'nvidia'."
        )


def get_model_name(model_type: Literal["text", "vision"] = "text") -> str:
    """
    Get the configured model name for the current provider.
    
    Args:
        model_type: Whether to get text or vision model name.
        
    Returns:
        Model name string.
    """
    runtime = current_runtime_config()
    return (
        runtime.vision_model_name or runtime.model_name or ""
        if model_type == "vision"
        else runtime.model_name or ""
    )


def validate_llm_config() -> dict[str, str | bool]:
    """
    Validate LLM configuration.
    
    Returns:
        Dictionary with validation results.
    """
    provider = settings.llm_provider
    
    try:
        # Try to instantiate both text and vision models
        text_llm = get_llm("text")
        vision_llm = get_llm("vision")
        
        return {
            "valid": True,
            "provider": provider,
            "text_model": get_model_name("text"),
            "vision_model": get_model_name("vision"),
            "message": f"LLM configuration valid for provider: {provider}",
        }
    except Exception as e:
        return {
            "valid": False,
            "provider": provider,
            "error": str(e),
            "message": f"LLM configuration invalid: {e}",
        }
