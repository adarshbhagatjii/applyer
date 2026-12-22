"""
LLM factory for provider-agnostic model instantiation.

Supports OpenAI, Anthropic, Google, and Groq with configurable switching.
"""

from typing import Literal

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI

from app.config import settings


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
    Google, and Groq providers via environment configuration.
    
    Args:
        model_type: Whether to use text or vision model.
        temperature: Override default temperature.
        streaming: Enable streaming responses.
        
    Returns:
        Configured LLM instance.
        
    Raises:
        ValueError: If provider configuration is invalid.
    """
    provider = settings.llm_provider
    
    if provider == "openai":
        return _get_openai_llm(model_type, temperature, streaming)
    elif provider == "anthropic":
        return _get_anthropic_llm(model_type, temperature, streaming)
    elif provider == "google":
        return _get_google_llm(model_type, temperature, streaming)
    elif provider == "groq":
        return _get_groq_llm(
            model_type,
            temperature,
            streaming,
            max_tokens,
            reasoning_effort,
        )
    else:
        raise ValueError(
            f"Unknown LLM provider: {provider}. "
            f"Must be 'openai', 'anthropic', 'google', or 'groq'."
        )


def _get_openai_llm(
    model_type: Literal["text", "vision"],
    temperature: float | None,
    streaming: bool,
) -> ChatOpenAI:
    """Get OpenAI LLM instance."""
    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY not configured")
    
    model_name = (
        settings.openai_vision_model
        if model_type == "vision"
        else settings.openai_model
    )
    
    temp = temperature if temperature is not None else settings.openai_temperature
    
    return ChatOpenAI(
        model=model_name,
        temperature=temp,
        api_key=settings.openai_api_key,
        streaming=streaming,
        timeout=settings.llm_timeout_seconds,
        max_retries=settings.max_retry_attempts,
    )


def _get_anthropic_llm(
    model_type: Literal["text", "vision"],
    temperature: float | None,
    streaming: bool,
) -> ChatAnthropic:
    """Get Anthropic LLM instance."""
    if not settings.anthropic_api_key:
        raise ValueError("ANTHROPIC_API_KEY not configured")
    
    # Anthropic models support both text and vision
    model_name = (
        settings.anthropic_vision_model
        if model_type == "vision"
        else settings.anthropic_model
    )
    
    temp = temperature if temperature is not None else settings.anthropic_temperature
    
    return ChatAnthropic(
        model=model_name,
        temperature=temp,
        anthropic_api_key=settings.anthropic_api_key,
        streaming=streaming,
        timeout=settings.llm_timeout_seconds,
        max_retries=settings.max_retry_attempts,
    )


def _get_google_llm(
    model_type: Literal["text", "vision"],
    temperature: float | None,
    streaming: bool,
) -> ChatGoogleGenerativeAI:
    """Get Google/Gemini LLM instance."""
    if not settings.google_api_key:
        raise ValueError("GOOGLE_API_KEY not configured")
    
    model_name = (
        settings.google_vision_model
        if model_type == "vision"
        else settings.google_model
    )
    
    temp = temperature if temperature is not None else settings.google_temperature
    
    return ChatGoogleGenerativeAI(
        model=model_name,
        temperature=temp,
        google_api_key=settings.google_api_key,
        streaming=streaming,
        timeout=settings.llm_timeout_seconds,
        max_retries=settings.max_retry_attempts,
    )


def _get_groq_llm(
    model_type: Literal["text", "vision"],
    temperature: float | None,
    streaming: bool,
    max_tokens: int | None = None,
    reasoning_effort: str | None = None,
) -> ChatGroq:
    """Get Groq LLM instance."""
    if not settings.groq_api_key:
        raise ValueError("GROQ_API_KEY not configured")
    
    model_name = (
        settings.groq_vision_model
        if model_type == "vision"
        else settings.groq_model
    )
    
    temp = temperature if temperature is not None else settings.groq_temperature
    
    return ChatGroq(
        model=model_name,
        temperature=temp,
        groq_api_key=settings.groq_api_key,
        streaming=streaming,
        timeout=settings.llm_timeout_seconds,
        max_retries=0,
        max_tokens=max_tokens,
        reasoning_effort=reasoning_effort,
    )


def get_model_name(model_type: Literal["text", "vision"] = "text") -> str:
    """
    Get the configured model name for the current provider.
    
    Args:
        model_type: Whether to get text or vision model name.
        
    Returns:
        Model name string.
    """
    provider = settings.llm_provider
    
    if provider == "openai":
        return (
            settings.openai_vision_model
            if model_type == "vision"
            else settings.openai_model
        )
    elif provider == "anthropic":
        return (
            settings.anthropic_vision_model
            if model_type == "vision"
            else settings.anthropic_model
        )
    elif provider == "google":
        return (
            settings.google_vision_model
            if model_type == "vision"
            else settings.google_model
        )
    elif provider == "groq":
        return (
            settings.groq_vision_model
            if model_type == "vision"
            else settings.groq_model
        )
    else:
        return "unknown"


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
