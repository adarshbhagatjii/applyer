"""Per-application LLM usage tracking propagated through async graph nodes."""

from contextvars import ContextVar, Token
from dataclasses import dataclass


@dataclass
class LLMUsage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    rate_limit_scope: str | None = None
    retry_after_seconds: float | None = None

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


_current_usage: ContextVar[LLMUsage | None] = ContextVar(
    "application_llm_usage",
    default=None,
)


def start_llm_usage_tracking() -> tuple[LLMUsage, Token]:
    usage = LLMUsage()
    return usage, _current_usage.set(usage)


def stop_llm_usage_tracking(token: Token) -> None:
    _current_usage.reset(token)


def record_llm_attempt() -> None:
    usage = _current_usage.get()
    if usage is not None:
        usage.calls += 1


def record_llm_tokens(input_tokens: int, output_tokens: int) -> None:
    usage = _current_usage.get()
    if usage is not None:
        usage.input_tokens += max(0, input_tokens)
        usage.output_tokens += max(0, output_tokens)


def record_rate_limit(scope: str, retry_after_seconds: float) -> None:
    usage = _current_usage.get()
    if usage is not None:
        usage.rate_limit_scope = scope
        usage.retry_after_seconds = retry_after_seconds
