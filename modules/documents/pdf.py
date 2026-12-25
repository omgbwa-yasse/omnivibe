"""Module 121 — minimal PDF writer (text, wrapped paragraphs, lines, pages) — no external library.

Text uses the standard Helvetica font with WinAnsi encoding: French accents are supported;
characters outside cp1252 are replaced by "?". Widths use Helvetica's average glyph width,
which is enough to wrap administrative letters and listings.
"""
from __future__ import annotations

from dataclasses import dataclass, field

A4 = (595, 842)
AVG_WIDTH = 0.5       # average Helvetica glyph width, in em


def wrap(text: str, width: float, size: int) -> list[str]:
    """Split text into lines that fit `width` points at font `size` (paragraphs kept)."""
    per_line = max(10, int(width / (size * AVG_WIDTH)))
    lines: list[str] = []
    for para in text.splitlines() or [""]:
        words, current = para.split(), ""
        if not words:
            lines.append("")
            continue
        for w in words:
            while len(w) > per_line:                      # very long word: hard cut
                if current:
                    lines.append(current)
                    current = ""
                lines.append(w[:per_line])
                w = w[per_line:]
            candidate = f"{current} {w}".strip()
            if len(candidate) > per_line:
                lines.append(current)
                current = w
            else:
                current = candidate
        lines.append(current)
    return lines


def _escape(text: str) -> bytes:
    raw = text.encode("cp1252", "replace")
    return raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


@dataclass
class Page:
    ops: list[bytes] = field(default_factory=list)

    def text(self, x: float, y: float, value: str, size: int = 10, bold: bool = False) -> None:
        font = b"/F2" if bold else b"/F1"
        self.ops.append(b"BT " + font + f" {size} Tf {x:.1f} {y:.1f} Td (".encode() + _escape(value) + b") Tj ET")

    def line(self, x1: float, y1: float, x2: float, y2: float, width: float = 0.5) -> None:
        self.ops.append(f"{width} w {x1:.1f} {y1:.1f} m {x2:.1f} {y2:.1f} l S".encode())

    def paragraph(self, x: float, y: float, value: str, width: float, size: int = 10, leading: float = 1.4) -> float:
        """Write wrapped text from (x, y) downwards; returns the y below the last line."""
        for line in wrap(value, width, size):
            self.text(x, y, line, size)
            y -= size * leading
        return y

    def rect(self, x: float, y: float, w: float, h: float) -> None:
        self.ops.append(f"0.5 w {x:.1f} {y:.1f} {w:.1f} {h:.1f} re S".encode())


@dataclass
class PdfDocument:
    title: str = ""
    pages: list[Page] = field(default_factory=list)

    def new_page(self) -> Page:
        page = Page()
        self.pages.append(page)
        return page

    def render(self) -> bytes:
        objects: list[bytes] = []

        def add(obj: bytes) -> int:
            objects.append(obj)
            return len(objects)

        catalog = add(b"")              # filled at the end
        pages_obj = add(b"")
        f1 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        f2 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        kids = []
        for page in self.pages:
            stream = b"\n".join(page.ops)
            content = add(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
            kids.append(add(
                b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %d %d] /Contents %d 0 R "
                b"/Resources << /Font << /F1 %d 0 R /F2 %d 0 R >> >> >>" % (pages_obj, A4[0], A4[1], content, f1, f2)))
        objects[catalog - 1] = b"<< /Type /Catalog /Pages %d 0 R >>" % pages_obj
        objects[pages_obj - 1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (
            b" ".join(b"%d 0 R" % k for k in kids), len(kids))
        info = add(b"<< /Title (" + _escape(self.title) + b") /Producer (Omni) >>")

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for i, obj in enumerate(objects, 1):
            offsets.append(len(out))
            out += b"%d 0 obj\n" % i + obj + b"\nendobj\n"
        xref = len(out)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
        out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
        out += b"trailer << /Size %d /Root %d 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
            len(objects) + 1, catalog, info, xref)
        return bytes(out)
