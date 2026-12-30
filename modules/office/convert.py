"""Conversions for keeping and for previews: any document of the office → PDF/A, PDF → TIFF, first page → picture.

A document opened in an editor is drawn from its content (pdf.py). A plain file becomes PDF/A when it is a PDF, a
picture or a text: the pages of a PDF are kept as pictures, with their text underneath so that it can still be searched.
"""
from __future__ import annotations

import io
import re
import threading

from django.core.cache import cache
from django.utils.translation import gettext as _

from omni.vertical import require

from . import kinds, pdf
from . import services as s
from .models import Document

THUMB = (440, 330)
_PDFIUM = threading.Lock()                               # the library reads one document at a time
DECLARED = re.compile(rb"pdfaid:part(?:>|=[\"'])\s*[1-4]")


def can(d: Document) -> bool:
    """RG18: is there a PDF/A of this document?"""
    if d.kind != "file":
        kind = kinds.enabled(d.entity_id).get(d.kind)
        return bool(kind and kind.pdf)
    return d.mime == "application/pdf" or d.mime.startswith("image/") and d.mime != "image/svg+xml" or (
        d.mime in ("text/plain", "text/markdown", "text/csv"))


def to_pdfa(d: Document, pages: int | None = None) -> tuple[bytes, set[str]]:
    """(file, characters that could not be drawn)."""
    require(can(d), "RG18", _("This type of file cannot be converted to PDF/A."), "format")
    try:
        if d.kind != "file":
            return s.editor(d).pdf(d.content, s.context(d), d.name, pages)
        data = s.original(d)
        if d.mime == "application/pdf":
            return from_pdf(data, d.name, pages)
        if d.mime.startswith("image/"):
            return from_picture(data, d.name, pages)
        from .richtext import from_plain
        return pdf.dump(from_plain(data.decode("utf-8-sig", "replace")), None, d.name, pages)
    except pdf.TooLong:
        require(False, "RG18", _("This document exceeds %(n)s pages: keep its original file instead.")
                % {"n": pdf.MAX_PAGES}, "format")
        raise


def from_picture(data: bytes, title: str, pages: int | None = None) -> tuple[bytes, set[str]]:
    from PIL import Image, ImageSequence
    c = pdf.Canvas(title, pages)
    try:
        with Image.open(io.BytesIO(data)) as img:
            many = img.format == "TIFF"
            for frame in ImageSequence.Iterator(img) if many else [img]:
                raw = io.BytesIO()
                if many:
                    frame.convert("RGB").save(raw, "PNG")
                one, w, h = c.picture(raw.getvalue() if many else data)
                if one is None:
                    raise ValueError("picture")
                a4 = (595.28, 841.89) if h >= w else (841.89, 595.28)
                c.page(*a4)
                k = min((a4[0] - 40) / w, (a4[1] - 40) / h, 1)
                c.image(one, (a4[0] - w * k) / 2, (a4[1] - h * k) / 2, w * k, h * k, title)
    except pdf.Full:
        pass
    except (OSError, ValueError, SyntaxError):
        require(False, "RG09", _("This file is damaged or protected: it stays available for download."), "file")
    return c.output(), c.lost


def _open(data: bytes):
    import pypdfium2 as pdfium
    try:
        return pdfium.PdfDocument(data)
    except pdfium.PdfiumError:
        require(False, "RG09", _("This file is damaged or protected: it stays available for download."), "file")
        raise


def from_pdf(data: bytes, title: str, pages: int | None = None, dpi: int = 200) -> tuple[bytes, set[str]]:
    """A file that already says it is PDF/A is kept as it is: redrawing it would lose its text and its signatures."""
    if DECLARED.search(data):
        return data, set()
    c = pdf.Canvas(title, pages)
    with _PDFIUM:
        source = _open(data)
        try:
            for page in source:
                w, h = page.get_size()
                c.page(w, h)
                img = page.render(scale=dpi / 72).to_pil().convert("RGB")
                raw = io.BytesIO()
                img.save(raw, "JPEG", quality=88)
                c.pdf.image(raw, 0, 0, w, h)
                text = page.get_textpage()
                left, _b, _r, top = page.get_cropbox()
                for i in range(text.count_rects()):
                    x1, y1, x2, y2 = text.get_rect(i)
                    line = text.get_text_bounded(x1, y1, x2, y2).replace("\r", " ").replace("\n", " ").strip()
                    if line and not page.get_rotation():
                        c.hidden(x1 - left, top - y1 - (y2 - y1) * 0.2, line, x2 - x1, (y2 - y1) * 0.9)
        except pdf.Full:
            pass
        finally:
            source.close()
    return c.output(), set()


def _gray(img) -> bool:
    small = img.convert("RGB").resize((200, 200))
    return all(abs(r - g) < 6 and abs(g - b) < 6 for _n, (r, g, b) in small.getcolors(40_000))


def to_tiff(data: bytes, dpi: int = 300, color: bool = True) -> bytes:
    """Every page in one TIFF file, compressed without loss; pages without colour are written in shades of gray."""
    out = io.BytesIO()
    with _PDFIUM:
        source = _open(data)

        def pages():
            for page in source:
                img = page.render(scale=dpi / 72).to_pil().convert("RGB")
                yield img if color and not _gray(img) else img.convert("L")
        try:
            all_pages = pages()
            first = next(all_pages)
            first.save(out, "TIFF", save_all=True, append_images=all_pages, compression="tiff_lzw", dpi=(dpi, dpi))
        finally:
            source.close()
    return out.getvalue()


def thumbnail(d: Document) -> bytes | None:
    """First page as a small WebP picture, kept in the cache until the document changes. None: nothing to show."""
    from PIL import Image
    stamp = d.edited_at or d.updated_at
    key = f"office:thumb:{d.pk}:{stamp.timestamp() if stamp else 0}"
    known = cache.get(key)
    if known is not None:
        return known or None
    data = b""
    try:
        if d.kind == "file" and d.mime.startswith("image/") and can(d):
            img = Image.open(io.BytesIO(s.original(d)))
            img.draft("RGB", (THUMB[0] * 2, THUMB[1] * 2))
        elif can(d) and (d.kind != "file" or d.mime == "application/pdf"):
            raw = s.original(d) if d.kind == "file" else to_pdfa(d, 1)[0]
            with _PDFIUM:
                source = _open(raw)
                try:
                    page = source[0]
                    img = page.render(scale=THUMB[0] / page.get_width()).to_pil()
                finally:
                    source.close()
        else:
            img = None
        if img is not None:
            img = img.convert("RGBA")
            img.thumbnail((THUMB[0], THUMB[1] * 4))
            paper = Image.new("RGB", img.size, "white")
            paper.paste(img, mask=img.getchannel("A"))
            out = io.BytesIO()
            paper.crop((0, 0, paper.width, min(paper.height, THUMB[1]))).save(out, "WEBP", quality=80)
            data = out.getvalue()
    except Exception:                                    # noqa: BLE001 — without a preview, the icon is shown
        data = b""
    cache.set(key, data, 7 * 86400)
    return data or None
