import io

import pytest
from PIL import Image, ImageDraw, ImageFont

from addons.ai_ocr import services as s
from omni import text_extract


def _image(text: str) -> bytes:
    img = Image.new("RGB", (900, 160), "white")
    try:
        font = ImageFont.truetype("arial.ttf", 64)
    except OSError:
        font = ImageFont.load_default()
    ImageDraw.Draw(img).text((20, 40), text, fill="black", font=font)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_extractor_registered_in_core():
    assert s.extractor in text_extract.EXTRACTORS


def test_other_types_left_alone():
    assert s.extractor(b"abc", "application/zip") is None


@pytest.mark.skipif(not s.binary(), reason="Tesseract absent")
def test_image_read_through_core():
    text = text_extract.extract(_image("INVOICE 2026"), "image/png")
    assert "INVOICE" in text.upper()


@pytest.mark.skipif(not s.binary(), reason="Tesseract absent")
def test_languages_kept_only_when_installed():
    assert "eng" in s.languages(s.binary()).split("+")
