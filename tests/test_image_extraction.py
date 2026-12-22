import pytest

from app.agents import extractor as extractor_module
from app.config import settings
from app.schemas.job_info import JobInfo


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("image_format", "expected_subtype"),
    [("jpg", "jpeg"), ("JPEG", "jpeg"), ("png", "png")],
)
async def test_image_extraction_uses_valid_data_url_mime(
    monkeypatch,
    image_format,
    expected_subtype,
):
    monkeypatch.setattr(settings, "free_llm", True)
    monkeypatch.setattr(settings, "rapid_ocr_enabled", False)
    calls = {}

    async def fake_invoke(messages, schema, **kwargs):
        calls["messages"] = messages
        calls["schema"] = schema
        calls["kwargs"] = kwargs
        return JobInfo(
            company="Example Corp",
            job_title="Software Engineer",
            job_description="Build and maintain software systems.",
            hr_emails=["jobs@example.com"],
        )

    monkeypatch.setattr(
        extractor_module,
        "invoke_structured_messages",
        fake_invoke,
    )

    result = await extractor_module.extractor_agent.extract_from_image(
        b"test image bytes",
        image_format,
    )

    image_url = calls["messages"][0].content[1]["image_url"]["url"]
    assert result.success is True
    assert calls["schema"] is JobInfo
    assert image_url.startswith(f"data:image/{expected_subtype};base64,")
    assert calls["kwargs"]["low_usage"] is True
    assert calls["kwargs"]["max_tokens"] == 3072
