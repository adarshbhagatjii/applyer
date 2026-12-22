"""Strict Groq structured output with no-LLM fallback parsing."""

import json
import re
import time
from typing import Any, Mapping, Sequence

from langchain_core.messages import BaseMessage
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel

from app.utils.llm_factory import get_llm
from app.utils.llm_limiter import estimate_tokens, groq_limiter, parse_reset_seconds
from app.utils.logging import agent_logger


class LLMAgentError(RuntimeError):
    pass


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
    value = (text or "").strip()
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


async def invoke_structured_prompt(
    prompt: ChatPromptTemplate,
    values: Mapping[str, Any],
    schema: type[BaseModel],
    *,
    temperature: float,
    max_tokens: int,
    agent_name: str,
) -> BaseModel:
    messages = prompt.format_messages(**values)
    return await invoke_structured_messages(
        messages,
        schema,
        temperature=temperature,
        max_tokens=max_tokens,
        agent_name=agent_name,
    )


async def invoke_structured_messages(
    messages: Sequence[BaseMessage],
    schema: type[BaseModel],
    *,
    temperature: float,
    max_tokens: int,
    agent_name: str,
    model_type: str = "text",
) -> BaseModel:
    text = "\n".join(str(message.content) for message in messages)
    estimated_input = estimate_tokens(text)
    estimated_output = max_tokens

    await groq_limiter.wait(estimated_input, estimated_output)
    started_at = groq_limiter.begin_call()

    llm = get_llm(model_type=model_type, temperature=temperature, max_tokens=max_tokens)
    json_schema = strict_json_schema(schema)
    response_format = {
        "type": "json_schema",
        "json_schema": {
            "name": schema.__name__,
            "strict": False,
            "schema": json_schema,
        },
    }

    for attempt in range(2):
        try:
            response = await llm.bind(response_format=response_format).ainvoke(list(messages))
            groq_limiter.update_from_headers(
                getattr(response, "response_metadata", {}).get("headers")
            )

            usage = getattr(response, "usage_metadata", None) or {}
            input_tokens = int(usage.get("input_tokens", estimated_input))
            output_tokens = int(usage.get("output_tokens", estimate_tokens(str(response.content))))
            await groq_limiter.record_usage(input_tokens, output_tokens)
            groq_limiter.finish_call(started_at, input_tokens, output_tokens)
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
                raise LLMAgentError(f"{agent_name} returned invalid JSON")
            return schema.model_validate(parsed)
        except LLMAgentError:
            raise
        except Exception as error:
            headers = _headers(error)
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
            raise LLMAgentError(f"{agent_name} LLM call failed: {error}") from error
