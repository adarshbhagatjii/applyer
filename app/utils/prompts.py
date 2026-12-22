"""Utilities for LangChain prompt templates."""


def escape_prompt_braces(prompt: str) -> str:
    """Escape literal JSON braces while preserving ChatPromptTemplate variables."""
    return prompt.replace("{", "{{").replace("}", "}}")


def compact_json(payload) -> str:
    """Serialize Pydantic objects or dictionaries as compact JSON."""
    import json

    if hasattr(payload, "model_dump"):
        payload = payload.model_dump(mode="json", exclude_none=True)
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"), default=str)
