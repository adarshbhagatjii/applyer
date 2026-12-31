import pytest
from pydantic import BaseModel, Field

from app.utils.llm_cache import extraction_cache, matching_cache
from app.utils.structured_output import (
    LLMAgentError,
    _extract_failed_generation,
    _parse_json_object,
    invoke_structured_messages,
    strict_json_schema,
)


class TinyResult(BaseModel):
    name: str = Field(min_length=1)
    score: float = Field(ge=0.0, le=10.0)
    optional_note: str | None = None


def test_strict_json_schema_requires_all_fields_and_disallows_extra_properties():
    schema = strict_json_schema(TinyResult)

    assert set(schema["required"]) == {"name", "score", "optional_note"}
    assert schema["additionalProperties"] is False
    assert schema["properties"]["optional_note"]


def test_failed_generation_payload_is_available_without_extra_llm_call():
    class ErrorWithBody(Exception):
        body = {
            "error": {
                "failed_generation": '{"name":"Acme","score":8.5,"optional_note":null}'
            }
        }

    parsed = _extract_failed_generation(ErrorWithBody())

    assert parsed == {"name": "Acme", "score": 8.5, "optional_note": None}


def test_ttl_caches_store_and_return_identical_payload_results():
    extraction_cache._items.clear()
    matching_cache._items.clear()

    extraction_key = extraction_cache.key("same job text")
    matching_key = matching_cache.key("same profile|same job")

    extraction_cache.set(extraction_key, {"company": "Acme"})
    matching_cache.set(matching_key, {"match_score": 8})

    assert extraction_cache.get(extraction_key) == {"company": "Acme"}
    assert matching_cache.get(matching_key) == {"match_score": 8}


def test_parse_json_object_strips_think_blocks():
    raw = '<think>Consider {"draft": true}</think>\n```json\n{"name":"Acme","score":9}\n```'
    assert _parse_json_object(raw) == {"name": "Acme", "score": 9}


@pytest.mark.asyncio
async def test_nvidia_retries_without_response_format_on_400(monkeypatch):
    from types import SimpleNamespace
    from langchain_core.messages import HumanMessage
    from app.services.user_settings import UserRuntimeConfig, use_runtime_config
    from app.utils import structured_output

    calls = []

    class FakeBound:
        async def ainvoke(self, messages):
            calls.append(("bound", len(messages)))
            err = RuntimeError("400 response_format not supported")
            err.status_code = 400
            raise err

    class FakeLLM:
        def bind(self, **kwargs):
            return FakeBound()

        async def ainvoke(self, messages):
            calls.append(("plain", len(messages)))
            return SimpleNamespace(
                content='<think>ok</think>{"name":"Acme","score":8.5,"optional_note":null}',
                usage_metadata={"input_tokens": 10, "output_tokens": 12},
                response_metadata={},
            )

    monkeypatch.setattr(structured_output, "get_llm", lambda **kwargs: FakeLLM())
    cfg = UserRuntimeConfig(
        user_id=1,
        provider="nvidia",
        api_key="nvapi-secret",
        model_name="nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
        vision_model_name=None,
        temperature=0.3,
        free_llm=False,
        rapid_ocr=False,
        dry_run=True,
    )
    with use_runtime_config(cfg):
        result = await invoke_structured_messages(
            [HumanMessage(content="extract")],
            TinyResult,
            temperature=0.2,
            max_tokens=128,
            agent_name="Extractor",
        )

    assert result == TinyResult(name="Acme", score=8.5, optional_note=None)
    assert calls == [("bound", 1), ("plain", 2)]
