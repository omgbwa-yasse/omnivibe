"""OCR of images and scans for every module, without touching them.

The core reads the text of files in one place (omni/text_extract.py): the global full-text search, the archives
index and the AI gateway all call it. This add-on plugs Tesseract into it, so an image or a scanned PDF attached
anywhere becomes readable text for all of them at once.

RG01 — images (PNG, JPEG, TIFF, BMP, GIF, WebP) and PDFs without a text layer are read; the others are left alone.
RG02 — the languages asked for are kept only if Tesseract has them installed (English at least).
RG03 — files above the size limit, and PDFs above the page limit, are not read (P02, P03).
RG04 — Tesseract runs with a time limit: a stuck file never blocks the indexing.
"""
from __future__ import annotations

import functools
import io
import os
import shutil
import subprocess
import tempfile

from omni.core.settings import get_setting

IMAGES = {"image/png", "image/jpeg", "image/tiff", "image/bmp", "image/gif", "image/webp"}
PDF = "application/pdf"
DEFAULT_PATHS = [r"C:\Program Files\Tesseract-OCR\tesseract.exe", "/usr/bin/tesseract", "/usr/local/bin/tesseract"]


def _setting(key: str, default):
    try:
        value = get_setting("ai_ocr", key)
    except Exception:  # noqa: BLE001 — outside a configured entity: the defaults
        value = None
    return default if value in (None, "") else value


def binary() -> str | None:
    configured = str(_setting("tesseract_path", "") or "")
    for candidate in [configured, shutil.which("tesseract") or "", *DEFAULT_PATHS]:
        if candidate and os.path.exists(candidate):
            return candidate
    return None


@functools.lru_cache(maxsize=4)
def installed_languages(exe: str) -> tuple[str, ...]:
    try:
        out = subprocess.run([exe, "--list-langs"], capture_output=True, text=True, timeout=15).stdout
    except (OSError, subprocess.SubprocessError):
        return ()
    return tuple(line.strip() for line in out.splitlines()[1:] if line.strip() and line.strip() != "osd")


def languages(exe: str) -> str:
    wanted = [x for x in str(_setting("languages", "fra+eng")).replace(",", "+").split("+") if x.strip()]
    have = installed_languages(exe)
    kept = [x.strip() for x in wanted if x.strip() in have]
    return "+".join(kept or (["eng"] if "eng" in have else list(have[:1]) or ["eng"]))


def read_image(data: bytes) -> str:
    exe = binary()
    if not exe:
        return ""
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "in.img")
        with open(src, "wb") as f:
            f.write(data)
        try:
            run = subprocess.run([exe, src, "stdout", "-l", languages(exe)], capture_output=True,
                                 timeout=int(_setting("timeout_seconds", 60)))
        except (OSError, subprocess.SubprocessError):
            return ""
    return run.stdout.decode("utf-8", "replace") if run.returncode == 0 else ""


def read_pdf(data: bytes) -> str:
    try:
        import pypdfium2 as pdfium  # noqa: PLC0415
    except ImportError:
        return ""
    doc = pdfium.PdfDocument(data)
    pages = []
    for i in range(min(len(doc), int(_setting("max_pages", 30)))):
        image = doc[i].render(scale=2).to_pil()
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        pages.append(read_image(buf.getvalue()))
    return "\n\n".join(p for p in pages if p.strip())


def extractor(data: bytes, mime: str) -> str | None:
    if len(data) > int(_setting("max_mb", 20)) * 1024 * 1024:
        return None
    if mime in IMAGES:
        return read_image(data) or None
    if mime == PDF:
        return read_pdf(data) or None
    return None


def register() -> None:
    from omni.text_extract import register_extractor
    register_extractor(extractor)


def read_view(request):
    """POST ai_ocr/read (multipart `file`) → {"text": …}: read a file now, e.g. to check a scan."""
    from django.http import JsonResponse

    from omni.api import _auth
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    f = request.FILES.get("file")
    if not f:
        return JsonResponse({"errors": {"file": ["Choisissez un fichier."]}}, status=422)
    import mimetypes
    mime = f.content_type or mimetypes.guess_type(f.name)[0] or ""
    text = extractor(f.read(), mime) or ""
    return JsonResponse({"text": text, "engine": bool(binary())})
