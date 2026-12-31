"""Strict Groq structured output with no-LLM fallback parsing."""

import json
import re
import asyncio
from typing import Any, Mapping, Sequence

from langchain_core.messages import BaseMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel

from app.config import settings
from app.utils.llm_factory import get_llm
from app.utils.llm_limiter import estimate_tokens, groq_limiter, parse_reset_seconds
from app.utils.logging import agent_logger
from app.utils.llm_usage import record_llm_attempt, record_llm_tokens, record_rate_limit
from app.services.user_settings import current_runtime_config


class LLMAgentError(RuntimeError):
    pass


class LLMRateLimitError(LLMAgentError):
    def __init__(self, scope: str, retry_after_seconds: float) -> None:
        self.scope = scope
        self.retry_after_seconds = retry_after_seconds
        duration = max(1, round(retry_after_seconds))
        super().__init__(
            f"Groq {scope} limit reached; wait about {duration} seconds before retrying."
        )


def _inline_refs(schema: Mapping[str, Any], defs: Mapping[str, Any]) -> Any:
    if isinstance(schema, list):
        return [_inline_refs(item, defs) for item in schema]
    if not isinstance(schema, dict):
        return schema

    result: dict[str, Any] = {}
    for key, value in schema.items():
        if key in {"$defs", "definitions", "title"}:
            continue
        if key == "$ref" and isinstance(value, str):
            name = value.rsplit("/", 1)[-1]
            if name in defs:
                return _inline_refs(defs[name], defs)
            continue
        result[key] = _inline_refs(value, defs)
    return result


def strict_json_schema(model: type[BaseModel]) -> dict[str, Any]:
    raw = model.model_json_schema()
    defs = raw.get("$defs", raw.get("definitions", {}))
    schema = _inline_refs(raw, defs)

    def strictify(value: Any) -> Any:
        if isinstance(value, list):
            return [strictify(item) for item in value]
        if not isinstance(value, dict):
            return value

        result = {key: strictify(child) for key, child in value.items()}
        if result.get("type") == "object" or "properties" in result:
            properties = result.get("properties", {})
            result["properties"] = properties
            result["required"] = list(properties.keys())
            result["additionalProperties"] = False
        return result

    return strictify(schema)


def _extract_failed_generation(error: Exception) -> dict[str, Any] | None:
    body = getattr(error, "body", None)
    if isinstance(body, Mapping):
        candidates = [body]
        nested = body.get("error") if isinstance(body.get("error"), Mapping) else None
        if nested:
            candidates.append(nested)
        for candidate in candidates:
            failed = candidate.get("failed_generation")
            if failed:
                parsed = _parse_json_object(str(failed))
                if parsed:
                    return parsed

    response = getattr(error, "response", None)
    if response is not None:
        try:
            response_body = response.json()
            if isinstance(response_body, Mapping):
                nested = response_body.get("error")
                failed = nested.get("failed_generation") if isinstance(nested, Mapping) else None
                if failed:
                    parsed = _parse_json_object(str(failed))
                    if parsed:
                        return parsed
        except Exception:
            pass

    text = str(error)
    match = re.search(r'"failed_generation"\s*:\s*"((?:[^"\\\\]|\\\\.)*)"', text)
    if match:
        try:
            failed = json.loads(f'"{match.group(1)}"')
            parsed = _parse_json_object(failed)
            if parsed:
                return parsed
        except Exception:
            pass
    return None


def _parse_json_object(text: str) -> dict[str, Any] | None:
    value = re.sub(r"<think>.*?</think>", "", text or "", flags=re.IGNORECASE | re.DOTALL).strip()
    value = re.sub(r"^```(?:json)?\s*", "", value, flags=re.IGNORECASE)
    value = re.sub(r"\s*```$", "", value)

    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        start = value.find("{")
        end = value.rfind("}")
        if start >= 0 and end > start:
            try:
                parsed = json.loads(value[start:end + 1])
                return parsed if isinstance(parsed, dict) else None
            except json.JSONDecodeError:
                return None
    return None


def _headers(error: Exception) -> Mapping[str, str] | None:
    response = getattr(error, "response", None)
    return getattr(response, "headers", None)


def _error_text(error: Exception) -> str:
    parts = [str(error)]
    body = getattr(error, "body", None)
    if body is None:
        response = getattr(error, "response", None)
        if response is not None:
            try:
                body = response.json()
            except Exception:
                body = None
    if body is not None:
        parts.append(body if isinstance(body, str) else json.dumps(body, default=str))
    return "\n".join(parts)


def _rate_limit_scope(error: Exception) -> str:
    text = _error_text(error)
    if re.search(
        r"\b(?:daily|per\s+day|tokens?\s+per\s+day|requests?\s+per\s+day|tpd|rpd)\b",
        text,
        flags=re.IGNORECASE,
    ):
        return "daily"
    return "per-minute"


def _rate_limit_wait(error: Exception, scope: str) -> float:
    headers = _headers(error) or {}
    normalized = {str(key).lower(): str(value) for key, value in headers.items()}
    for key in (
        "retry-after",
        "x-ratelimit-reset-tokens",
        "x-ratelimit-reset-requests",
    ):
        seconds = parse_reset_seconds(normalized.get(key))
        if seconds > 0:
            return seconds

    match = re.search(
        r"(?:retry|try again)(?:\s+after|\s+in)?\s+"
        r"(\d+(?:\.\d+)?)\s*(milliseconds?|ms|seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h)\b",
        _error_text(error),
        flags=re.IGNORECASE,
    )
    if match:
        amount = float(match.group(1))
        unit = match.group(2).lower()
        if unit in {"ms", "millisecond", "milliseconds"}:
            return amount / 1000
        if unit in {"m", "min", "mins", "minute", "minutes"}:
            return amount * 60
        if unit in {"h", "hr", "hrs", "hour", "hours"}:
            return amount * 3600
        return amount
    return 86400.0 if scope == "daily" else 60.0


async def invoke_structured_prompt(
    prompt: ChatPromptTemplate,
    values: Mapping[str, Any],
    schema: type[BaseModel],
    *,
    temperature: float,
    max_tokens: int,
    agent_name: str,
    low_usage: bool = False,
) -> BaseModel:
    messages = prompt.format_messages(**values)
    return await invoke_structured_messages(
        messages,
        schema,
        temperature=temperature,
        max_tokens=max_tokens,
        agent_name=agent_name,
        low_usage=low_usage,
    )


def _safe_error_summary(error: Exception, api_key: str | None) -> str:
    text = str(error).strip()
    if api_key:
        text = text.replace(api_key, "[REDACTED]")
    return text[:400]


def _should_retry_without_response_format(error: Exception, status: Any) -> bool:
    if status in {400, 422}:
        return True
    text = _error_text(error).lower()
    return any(
        token in text
        for token in (
            "response_format",
            "json_schema",
            "additionalproperties",
            "guided_json",
            "not supported",
            "unsupported",
        )
    )


async def invoke_structured_messages(
    messages: Sequence[BaseMessage],
    schema: type[BaseModel],
    *,
    temperature: float,
    max_tokens: int,
    agent_name: str,
    model_type: str = "text",
    low_usage: bool = False,
) -> BaseModel:
    text = "\n".join(str(message.content) for message in messages)
    estimated_input = estimate_tokens(text)
    estimated_output = max_tokens

    await groq_limiter.wait(estimated_input, estimated_output)
    started_at = groq_limiter.begin_call()

    llm = get_llm(
        model_type=model_type,
        temperature=temperature,
        max_tokens=max_tokens,
        reasoning_effort="low" if low_usage else None,
    )
    json_schema = strict_json_schema(schema)
    response_format = {
        "type": "json_schema",
        "json_schema": {
            "name": schema.__name__,
            "strict": False,
            "schema": json_schema,
        },
    }

    runtime = current_runtime_config()
    use_response_format = True
    fallback_messages = list(messages) + [
        HumanMessage(
            content=(
                "Respond ONLY with a single valid JSON object matching this schema "
                "(no markdown fences, no commentary):\n"
                + json.dumps(json_schema)
            )
        )
    ]

    for attempt in range(2):
        try:
            record_llm_attempt()
            if use_response_format:
                response = await llm.bind(response_format=response_format).ainvoke(list(messages))
            else:
                response = await llm.ainvoke(fallback_messages)
            groq_limiter.update_from_headers(
                getattr(response, "response_metadata", {}).get("headers")
            )

            usage = getattr(response, "usage_metadata", None) or {}
            input_tokens = int(usage.get("input_tokens", estimated_input))
            output_tokens = int(usage.get("output_tokens", estimate_tokens(str(response.content))))
            await groq_limiter.record_usage(input_tokens, output_tokens)
            groq_limiter.finish_call(started_at, input_tokens, output_tokens)
            record_llm_tokens(input_tokens, output_tokens)
            agent_logger.info(
                "LLM call complete",
                agent=agent_name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                limiter=groq_limiter.snapshot(),
            )

            content = str(response.content).strip()
            parsed = _parse_json_object(content)
            if parsed is None:
                finish_reason = getattr(response, "response_metadata", {}).get("finish_reason")
                agent_logger.warning(
                    "Structured LLM returned invalid JSON",
                    agent=agent_name,
                    provider=runtime.provider,
                    model=runtime.model_name,
                    finish_reason=finish_reason,
                    output_tokens=output_tokens,
                    content_length=len(content),
                    content_preview=content[:300],
                )
                raise LLMAgentError(f"{agent_name} returned invalid JSON")
            return schema.model_validate(parsed)
        except LLMAgentError:
            raise
        except Exception as error:
            headers = _headers(error)
            response = getattr(error, "response", None)
            status = getattr(error, "status_code", None) or getattr(response, "status_code", None)

            if low_usage and current_runtime_config().provider == "groq" and status == 429:
                scope = _rate_limit_scope(error)
                retry_after = _rate_limit_wait(error, scope)
                groq_limiter.update_from_headers(headers, include_retry_after=False)
                groq_limiter.finish_call(started_at, estimated_input, 0)
                record_rate_limit(scope, retry_after)

                if scope == "daily":
                    raise LLMRateLimitError(scope, retry_after) from error

                if attempt == 0:
                    groq_limiter.mark_retry()
                    await asyncio.sleep(retry_after)
                    await groq_limiter.wait(estimated_input, estimated_output)
                    continue

                raise LLMRateLimitError(scope, retry_after) from error

            groq_limiter.update_from_headers(headers)

            failed = _extract_failed_generation(error)
            if failed is not None:
                try:
                    parsed = schema.model_validate(failed)
                    groq_limiter.finish_call(started_at, estimated_input, estimated_output)
                    return parsed
                except Exception as validation_error:
                    raise LLMAgentError(
                        f"{agent_name} failed structured output validation: {validation_error}"
                    ) from error

            if (
                use_response_format
                and attempt == 0
                and runtime.provider == "nvidia"
                and _should_retry_without_response_format(error, status)
            ):
                use_response_format = False
                agent_logger.warning(
                    "Retrying NVIDIA call without response_format",
                    agent=agent_name,
                    provider=runtime.provider,
                    model=runtime.model_name,
                    status=status,
                    error_type=type(error).__name__,
                )
                continue

            status = getattr(error, "status_code", None)
            if status == 429 and attempt == 0:
                groq_limiter.mark_retry()
                retry_after = 0.0
                if headers:
                    retry_after = parse_reset_seconds(headers.get("retry-after"))
                    if retry_after <= 0:
                        retry_after = parse_reset_seconds(headers.get("x-ratelimit-reset-tokens"))
                groq_limiter._retry_wait = max(retry_after, 1.0)
                await groq_limiter.wait(estimated_input, estimated_output)
                continue

            groq_limiter.finish_call(started_at, estimated_input, estimated_output)
            agent_logger.warning(
                "Structured LLM call failed",
                agent=agent_name,
                provider=runtime.provider,
                model=runtime.model_name,
                status=status,
                error_type=type(error).__name__,
                error=_safe_error_summary(error, runtime.api_key),
            )
            raise LLMAgentError(
                f"{agent_name} LLM call failed; verify provider settings and retry."
            ) from None
