# ruff: noqa: E501 — the Office Open XML parts below are kept on one line each, as in the standard.
"""Word (.docx, written by hand: no dependency) and Excel (.xlsx, openpyxl) files from the assistant's content."""

from __future__ import annotations

import io
import re
import zipfile
from xml.sax.saxutils import escape

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

_CT = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
</Types>"""
_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""
_DOC_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>
</Relationships>"""
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def _style(sid: str, name: str, size: int, bold: bool = False, before: int = 0, after: int = 120) -> str:
    b = "<w:b/>" if bold else ""
    return (
        f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/><w:basedOn w:val="Normal"/>'
        f'<w:pPr><w:keepNext/><w:spacing w:before="{before}" w:after="{after}"/></w:pPr>'
        f'<w:rPr>{b}<w:sz w:val="{size}"/></w:rPr></w:style>'
    )


_STYLES = (
    f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {W}>'
    '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>'
    '<w:sz w:val="22"/><w:lang w:val="fr-FR"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr>'
    '<w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
    '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
    + _style("Title", "Title", 36, True, 0, 240)
    + _style("Heading1", "heading 1", 30, True, 240)
    + _style("Heading2", "heading 2", 26, True, 200)
    + _style("Heading3", "heading 3", 23, True, 160)
    + '<w:style w:type="table" w:styleId="Grid"><w:name w:val="Table Grid"/><w:tblPr><w:tblBorders>'
    + "".join(
        f'<w:{s} w:val="single" w:sz="4" w:color="999999"/>'
        for s in ("top", "left", "bottom", "right", "insideH", "insideV")
    )
    + "</w:tblBorders></w:tblPr></w:style></w:styles>"
)
_NUMBERING = (
    f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering {W}>'
    '<w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/>'
    '<w:lvlText w:val="•"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>'
    '<w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/>'
    '<w:lvlText w:val="%1."/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>'
    '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
    '<w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num></w:numbering>'
)


def _runs(text: str) -> str:
    """**bold** and *italic* inside a line."""
    out = []
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not part:
            continue
        rpr = ""
        if part.startswith("**") and part.endswith("**"):
            part, rpr = part[2:-2], "<w:rPr><w:b/></w:rPr>"
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            part, rpr = part[1:-1], "<w:rPr><w:i/></w:rPr>"
        out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
    return "".join(out)


def _p(text: str, style: str = "", num: int = 0) -> str:
    ppr = ""
    if style or num:
        ppr = (
            "<w:pPr>"
            + (f'<w:pStyle w:val="{style}"/>' if style else "")
            + (f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{num}"/></w:numPr>' if num else "")
            + "</w:pPr>"
        )
    return f"<w:p>{ppr}{_runs(text)}</w:p>"


def _table(rows: list[list[str]]) -> str:
    cells = []
    for i, row in enumerate(rows):
        tcs = "".join(
            f'<w:tc><w:tcPr><w:tcW w:w="0" w:type="auto"/></w:tcPr>{_p(f"**{c}**" if i == 0 and c else c)}</w:tc>'
            for c in row
        )
        cells.append(f"<w:tr>{tcs}</w:tr>")
    return (
        '<w:tbl><w:tblPr><w:tblStyle w:val="Grid"/><w:tblW w:w="5000" w:type="pct"/></w:tblPr>'
        + "".join(cells)
        + "</w:tbl><w:p/>"
    )


def docx(title: str, markdown: str) -> bytes:
    body, lines, i = [], markdown.replace("\r\n", "\n").split("\n"), 0
    if title and not markdown.lstrip().startswith("# "):
        body.append(_p(title, "Title"))
    while i < len(lines):
        line = lines[i].rstrip()
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    rows.append(cells)
                i += 1
            body.append(_table(rows))
            continue
        if line.strip() == "---":
            body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        elif m := re.match(r"^(#{1,3})\s+(.*)", line):
            level = len(m.group(1))
            body.append(_p(m.group(2), "Title" if level == 1 and not body else f"Heading{level}"))
        elif m := re.match(r"^\s*[-*•]\s+(.*)", line):
            body.append(_p(m.group(1), num=1))
        elif m := re.match(r"^\s*\d+[.)]\s+(.*)", line):
            body.append(_p(m.group(1), num=2))
        elif line.strip():
            body.append(_p(line.strip()))
        i += 1
    doc = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W}><w:body>'
        + "".join(body)
        + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1418" w:right="1418" w:bottom="1418" '
        'w:left="1418" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>'
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", _CT)
        z.writestr("_rels/.rels", _RELS)
        z.writestr("word/_rels/document.xml.rels", _DOC_RELS)
        z.writestr("word/document.xml", doc)
        z.writestr("word/styles.xml", _STYLES)
        z.writestr("word/numbering.xml", _NUMBERING)
    return buf.getvalue()


def xlsx(sheets: list[dict]) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)
    for n, sheet in enumerate(sheets or [{"name": "Feuille 1", "rows": []}]):
        name = re.sub(r"[\[\]:*?/\\]", " ", str(sheet.get("name") or f"Feuille {n + 1}"))[:31]
        ws = wb.create_sheet(name)
        rows = sheet.get("rows") or []
        for row in rows:
            ws.append([c if isinstance(c, (int, float)) or c is None else str(c) for c in row])
        if rows:
            for cell in ws[1]:
                cell.font = Font(bold=True)
                cell.fill = PatternFill("solid", fgColor="E8EAF6")
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            for col in range(1, max(len(r) for r in rows) + 1):
                width = max((len(str(r[col - 1])) for r in rows if len(r) >= col and r[col - 1] is not None), default=8)
                ws.column_dimensions[get_column_letter(col)].width = min(max(width + 2, 8), 60)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


PDF = "application/pdf"
PPTX = "application/vnd.openxmlformats-officedocument.presentationml.presentation"


def _plain(markdown: str) -> str:
    """Markdown to the plain text the PDF engine of module 121 wraps (headings in capitals, bullets kept)."""
    out = []
    for line in markdown.replace("\r\n", "\n").split("\n"):
        s = line.rstrip()
        if re.match(r"^\|?\s*:?-{3,}", s) and "|" in s:  # table separator
            continue
        if s.strip() == "---":
            out.append("")
            continue
        h = re.match(r"^(#{1,6})\s+(.*)", s)
        if h:
            s = h.group(2).upper() if len(h.group(1)) <= 2 else h.group(2)
            out += ["", s]
            continue
        if s.startswith("|"):
            s = "   ".join(c.strip() for c in s.strip("|").split("|"))
        s = re.sub(r"^\s*[-*]\s+", "• ", s)
        s = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: m.group(1) or m.group(2), s)
        s = re.sub(r"(?<!\*)\*(?!\*)(.+?)\*", r"\1", s)
        out.append(s)
    return "\n".join(out).strip()


def pdf(entity_id: int, title: str, markdown: str) -> bytes:
    """A4 PDF with the entity's letterhead and mandatory mentions (module 121 Documents)."""
    from modules.documents.services import render_pdf

    return render_pdf(entity_id=entity_id, body=_plain(markdown), title=title)


def pptx(title: str, slides: list[dict], subtitle: str = "") -> bytes:
    """16:9 deck: a title slide, then one slide per item {title, bullets: [...], notes}."""
    import io

    from pptx import Presentation
    from pptx.util import Inches, Pt

    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    first = deck.slides.add_slide(deck.slide_layouts[0])
    first.shapes.title.text = title
    if len(first.placeholders) > 1:
        first.placeholders[1].text = subtitle
    for item in slides:
        slide = deck.slides.add_slide(deck.slide_layouts[1])
        slide.shapes.title.text = str(item.get("title", ""))
        body = slide.placeholders[1]
        body.left, body.top, body.width, body.height = Inches(0.8), Inches(1.6), Inches(11.7), Inches(5.4)
        frame = body.text_frame
        frame.clear()
        for i, bullet in enumerate(item.get("bullets") or []):
            p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
            text = str(bullet)
            p.level = 1 if text.startswith(("  ", "\t")) else 0
            p.text = text.strip().lstrip("-• ").strip()
            for run in p.runs:
                run.font.size = Pt(22 if p.level == 0 else 18)
        if item.get("notes"):
            slide.notes_slide.notes_text_frame.text = str(item["notes"])
    buf = io.BytesIO()
    deck.save(buf)
    return buf.getvalue()
