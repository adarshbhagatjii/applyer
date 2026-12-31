from dataclasses import replace
from io import BytesIO
from unittest.mock import AsyncMock

import pytest
from PIL import Image

from app.agents import extractor as extractor_module
from app.schemas.job_info import ExtractionResult, JobInfo
from app.services.user_settings import current_runtime_config
from app.utils import rapid_ocr


class FakeRapidOCREngine:
    def __init__(self, result):
        self.result = result
        self.image = None

    def __call__(self, image):
        self.image = image
        return self.result, [0.1]


def _png_bytes():
    buffer = BytesIO()
    Image.new("RGB", (4, 4), color="white").save(buffer, format="PNG")
    return buffer.getvalue()


def test_rapid_ocr_joins_detected_lines(monkeypatch):
    engine = FakeRapidOCREngine(
        [
            [[0, 0, 1, 1], "Senior Software Engineer", 0.99],
            [[0, 1, 1, 2], "jobs@example.com", 0.98],
        ]
    )
    monkeypatch.setattr(rapid_ocr, "_get_engine", lambda: engine)

    text = rapid_ocr._extract_text(_png_bytes())

    assert text == "Senior Software Engineer\njobs@example.com"
    assert engine.image.shape == (4, 4, 3)


def test_rapid_ocr_fails_clearly_when_no_text_is_found(monkeypatch):
    monkeypatch.setattr(
        rapid_ocr,
        "_get_engine",
        lambda: FakeRapidOCREngine(None),
    )

    with pytest.raises(ValueError, match="no readable text"):
        rapid_ocr._extract_text(_png_bytes())


@pytest.mark.asyncio
async def test_image_extraction_feeds_ocr_text_into_existing_text_flow(monkeypatch):
    runtime = current_runtime_config()
    monkeypatch.setattr(
        extractor_module,
        "current_runtime_config",
        lambda: replace(runtime, rapid_ocr=True),
    )
    ocr = AsyncMock(return_value="Company: Example Corp\njobs@example.com")
    monkeypatch.setattr(
        extractor_module,
        "extract_text_with_rapid_ocr",
        ocr,
    )
    job = JobInfo(
        company="Example Corp",
        job_title="Software Engineer",
        job_description="Build and maintain software systems.",
        hr_emails=["jobs@example.com"],
    )
    extraction = ExtractionResult(success=True, job_info=job)
    text_extractor = AsyncMock(return_value=extraction)
    monkeypatch.setattr(
        extractor_module.extractor_agent,
        "extract_from_text",
        text_extractor,
    )
    monkeypatch.setattr(
        extractor_module,
        "invoke_structured_messages",
        _unexpected_vision_call,
    )

    result = await extractor_module.extractor_agent.extract_from_image(b"image")

    assert result.success is True
    assert result.job_info.extraction_method == "ocr"
    ocr.assert_awaited_once_with(b"image")
    text_extractor.assert_awaited_once_with("Company: Example Corp\njobs@example.com")


async def _unexpected_vision_call(*args, **kwargs):
    raise AssertionError("Vision LLM should not be called when RapidOCR is enabled")
