"""Local image-to-text extraction using RapidOCR."""

import asyncio
from io import BytesIO
import threading
from typing import Any


_engine: Any | None = None
_engine_init_lock = threading.Lock()
_engine_run_lock = threading.Lock()


def _get_engine() -> Any:
    global _engine
    if _engine is None:
        with _engine_init_lock:
            if _engine is None:
                try:
                    from rapidocr_onnxruntime import RapidOCR
                except ImportError as error:
                    raise RuntimeError(
                        "RapidOCR is enabled but not installed; install requirements.txt"
                    ) from error
                _engine = RapidOCR()
    return _engine


def _extract_text(image_data: bytes) -> str:
    if not image_data:
        raise ValueError("RapidOCR received an empty image")

    import numpy as np
    from PIL import Image, UnidentifiedImageError

    try:
        with Image.open(BytesIO(image_data)) as image:
            image.load()
            image_array = np.asarray(image.convert("RGB"))
    except (UnidentifiedImageError, OSError) as error:
        raise ValueError("RapidOCR could not decode the uploaded image") from error

    with _engine_run_lock:
        result, _ = _get_engine()(image_array)

    if result is None:
        raise ValueError("RapidOCR found no readable text in the uploaded image")

    if hasattr(result, "txts"):
        lines = result.txts
    else:
        lines = [item[1] for item in result if len(item) > 1]

    text = "\n".join(str(line).strip() for line in lines if str(line).strip())
    if not text:
        raise ValueError("RapidOCR found no readable text in the uploaded image")
    return text


async def extract_text(image_data: bytes) -> str:
    """Run RapidOCR without blocking the application's async event loop."""
    return await asyncio.to_thread(_extract_text, image_data)
