import pytest
from pydantic import BaseModel, Field

from app.utils.llm_cache import extraction_cache, matching_cache
from app.utils.structured_output import (
    LLMAgentError,
    _extract_failed_generation,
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
