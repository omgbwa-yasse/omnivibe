"""Text extraction with the standard library only: plain text, CSV, HTML/XML, office documents (DOCX, ODT, XLSX,
PPTX — ZIP of XML), and PDF text operators (uncompressed or Flate streams). Scanned images need OCR: not done here."""

from __future__ import annotations

import html
import io
import re
import zipfile
import zlib

TEXT = {"text/plain", "text/csv", "text/markdown", "application/json", "text/xml", "application/xml"}
HTML = {"text/html"}
OFFICE = {
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ["word/document.xml"],
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": [r"ppt/slides/slide\d+\.xml"],
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ["xl/sharedStrings.xml"],
    "application/vnd.oasis.opendocument.text": ["content.xml"],
    "application/vnd.oasis.opendocument.spreadsheet": ["content.xml"],
}
PDF = {"application/pdf"}
TAG = re.compile(r"<[^>]+>")
SPACES = re.compile(r"[ \t\r\f\v]+")


class Unsupported(Exception):
    pass


def _clean(text: str) -> str:
    lines = (SPACES.sub(" ", ln).strip() for ln in text.splitlines())
    return "\n".join(ln for ln in lines if ln)


def _decode(data: bytes) -> str:
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1", "ignore")


def _markup(xml: str) -> str:
    xml = re.sub(r"</(w:p|text:p|text:h|a:p|p|div|br|tr|li|h\d)>|<(w:br|w:tab|text:tab|br)\s*/?>", "\n", xml)
    xml = re.sub(r"<(script|style)\b.*?</\1>", " ", xml, flags=re.S | re.I)
    return html.unescape(TAG.sub(" ", xml))


def _office(data: bytes, parts: list[str]) -> str:
    out = []
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = sorted(z.namelist())
        for pat in parts:
            for n in names:
                if re.fullmatch(pat, n):
                    out.append(_markup(z.read(n).decode("utf-8", "ignore")))
    return "\n".join(out)


STREAM = re.compile(rb"<<(.*?)>>\s*stream\r?\n(.*?)\r?\nendstream", re.S)
SHOW = re.compile(rb"\((?:\\.|[^\\)])*\)\s*(?:Tj|'|\")|\[(?:[^\]]*)\]\s*TJ|T\*|Td|TD|ET")
LITERAL = re.compile(rb"\(((?:\\.|[^\\)])*)\)")
ESC = {b"n": b"\n", b"r": b"", b"t": b" ", b"b": b"", b"f": b"", b"(": b"(", b")": b")", b"\\": b"\\"}


def _unescape(s: bytes) -> bytes:
    def rep(m):
        e = m.group(1)
        if e[:1].isdigit():
            return bytes([int(e, 8) & 0xFF])
        return ESC.get(e, e)

    return re.sub(rb"\\([0-7]{1,3}|.)", rep, s, flags=re.S)


def _pdf(data: bytes) -> str:
    out = []
    for head, body in STREAM.findall(data):
        if b"/FlateDecode" in head:
            try:
                body = zlib.decompress(body)
            except zlib.error:
                continue
        elif b"/Filter" in head:
            continue  # images or other encodings
        for op in SHOW.finditer(body):
            tok = op.group(0)
            if tok in (b"T*", b"Td", b"TD", b"ET"):
                out.append(b"\n")
                continue
            out.extend(_unescape(m.group(1)) for m in LITERAL.finditer(tok))
    return _decode(b"".join(out).replace(b"\n\n", b"\n"))


# Extra extractors added by add-ons (e.g. OCR of images and scans, ai_ocr): fn(data, mime) -> text or None.
# Tried for the types the core does not read, and for PDFs without a text layer (scans).
EXTRACTORS: list = []


def register_extractor(fn) -> None:
    if fn not in EXTRACTORS:
        EXTRACTORS.append(fn)


def _extra(data: bytes, mime: str) -> str | None:
    for fn in EXTRACTORS:
        try:
            text = fn(data, mime)
        except Exception:  # noqa: BLE001 — an extractor never breaks the reading of a file
            text = None
        if text:
            return _clean(text)
    return None


def extract(data: bytes, mime: str) -> str:
    if mime in PDF:
        text = _clean(_pdf(data))
        return text if text.strip() else (_extra(data, mime) or text)
    if mime in TEXT:
        return _clean(_decode(data))
    if mime in HTML:
        return _clean(_markup(_decode(data)))
    if mime in OFFICE:
        return _clean(_office(data, OFFICE[mime]))
    if (text := _extra(data, mime)) is not None:
        return text
    raise Unsupported(mime)
