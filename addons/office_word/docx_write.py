"""Content of the Word editor → .docx file (python-docx)."""
from __future__ import annotations

import io
import re
from xml.sax.saxutils import escape

from docx import Document as Docx
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

from modules.office.richtext import inline_text

from .tex import to_omml

SIZES = {"A4": (210, 297), "A5": (148, 210), "Letter": (216, 279)}
ALIGN = {"center": WD_ALIGN_PARAGRAPH.CENTER, "right": WD_ALIGN_PARAGRAPH.RIGHT, "justify": WD_ALIGN_PARAGRAPH.JUSTIFY}
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
PX = 9525                                                # EMU per CSS pixel
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NUMBERS = {"a": "lowerLetter", "A": "upperLetter", "i": "lowerRoman", "I": "upperRoman"}
SIGNS = {"circle": "\u25cb", "square": "\u25a0", "dash": "\u2013", "check": "\u2713"}
FOOT = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes"
FOOT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"


def _number(value, low: float, high: float) -> float | None:
    try:
        n = float(value)
    except (TypeError, ValueError):
        return None
    return min(high, max(low, n)) if n else None


def _field(p, code: str, shown: str = "1") -> None:
    """A Word field (page number…) with the text shown until Word computes it."""
    for kind in ("begin", None, "separate", "text", "end"):
        r = p.add_run()
        if kind is None:
            el = OxmlElement("w:instrText")
            el.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            el.text = f" {code} "
        elif kind == "text":
            r.text = shown
            continue
        else:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        r._r.append(el)


def rgb(value) -> str | None:
    """`#rrggbb`, `#rgb` or `rgb(…)` → RRGGBB."""
    v = str(value or "").strip().lower()
    if m := re.fullmatch(r"#([0-9a-f]{6})", v):
        return m[1].upper()
    if m := re.fullmatch(r"#([0-9a-f])([0-9a-f])([0-9a-f])", v):
        return "".join(c * 2 for c in m.groups()).upper()
    if m := re.match(r"rgba?\((\d+)[ ,]+(\d+)[ ,]+(\d+)", v):
        return "".join(f"{min(255, int(c)):02X}" for c in m.groups())
    return None


def points(value) -> float | None:
    m = re.fullmatch(r"([\d.]+)(pt|px)?", str(value or "").strip())
    if not m:
        return None
    size = float(m[1]) * (0.75 if m[2] == "px" else 1)
    return size if 1 <= size <= 400 else None


def _shade(props, color: str) -> None:
    el = OxmlElement("w:shd")
    el.set(qn("w:val"), "clear")
    el.set(qn("w:color"), "auto")
    el.set(qn("w:fill"), color)
    props.append(el)


class Writer:
    def __init__(self, ctx, title: str):
        self.ctx, self.d = ctx, Docx()
        self.d.core_properties.title = title[:250]
        self.d.core_properties.author = ""
        self.d.styles["Normal"].font.name = "Calibri"
        self.d.styles["Normal"].font.size = Pt(11)
        self.notes: list[str] = []
        self.marks = 0
        self.heads: list[tuple[int, str]] = []

    # ── text ──
    def run(self, p, node: dict, parent=None) -> None:
        kind = node.get("type")
        if kind == "hardBreak":
            p.add_run().add_break()
            return
        attrs = node.get("attrs") or {}
        if kind == "chip":
            node, kind = {"type": "text", "text": str(attrs.get("label") or "")}, "text"
        elif kind == "equation":
            p._p.append(to_omml(CONTROL.sub("", str(attrs.get("tex") or ""))))
            return
        elif kind == "footnote":
            self.notes.append(CONTROL.sub("", str(attrs.get("note") or "")))
            r = p.add_run()
            r.font.superscript = True
            ref = OxmlElement("w:footnoteReference")
            ref.set(qn("w:id"), str(len(self.notes)))
            r._r.append(ref)
            return
        elif kind == "bookmark":
            self.marks += 1
            for tag in ("bookmarkStart", "bookmarkEnd"):
                el = OxmlElement(f"w:{tag}")
                el.set(qn("w:id"), str(self.marks))
                if tag == "bookmarkStart":
                    el.set(qn("w:name"), self.anchor(attrs.get("key")))
                p._p.append(el)
            return
        if kind != "text":
            for c in node.get("content") or []:
                self.run(p, c)
            return
        marks = {m.get("type"): m.get("attrs") or {} for m in node.get("marks") or []}
        r = p.add_run(CONTROL.sub("", node.get("text", "")))
        f = r.font
        f.bold, f.italic = ("bold" in marks) or None, ("italic" in marks) or None
        f.underline, f.strike = ("underline" in marks) or None, ("strike" in marks) or None
        if "superscript" in marks:
            f.superscript = True
        elif "subscript" in marks:
            f.subscript = True
        style = marks.get("textStyle", {})
        if color := rgb(style.get("color")):
            f.color.rgb = RGBColor.from_string(color)
        if size := points(style.get("fontSize")):
            f.size = Pt(size)
        if family := str(style.get("fontFamily") or "").split(",")[0].strip("\"' "):
            f.name = CONTROL.sub("", family)[:60]
        if "code" in marks:
            f.name = "Courier New"
        if shade := rgb(marks.get("highlight", {}).get("color") or style.get("backgroundColor")) or (
                "FFF2A8" if "highlight" in marks else None):
            _shade(r._r.get_or_add_rPr(), shade)
        href = str(marks.get("link", {}).get("href") or "")
        if re.match(r"(https?://|mailto:|#bm-)", href, re.I):
            link = OxmlElement("w:hyperlink")
            if href.startswith("#"):
                link.set(qn("w:anchor"), self.anchor(href[4:]))
            else:
                link.set(qn("r:id"), p.part.relate_to(href, RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
            if not color:
                f.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
            f.underline = True
            p._p.append(link)
            link.append(r._r)

    @staticmethod
    def anchor(key) -> str:
        return "bm_" + re.sub(r"\W", "_", str(key or ""))[:36]

    def text(self, p, node: dict) -> None:
        attrs = node.get("attrs") or {}
        fmt = p.paragraph_format
        if indent := _number(attrs.get("indent"), 0, 12):
            fmt.left_indent = Mm(10 * indent)
        if before := _number(attrs.get("before"), 0, 72):
            fmt.space_before = Pt(before)
        if after := _number(attrs.get("after"), 0, 72):
            fmt.space_after = Pt(after)
        if attrs.get("textAlign") in ALIGN:
            p.alignment = ALIGN[attrs["textAlign"]]
        for c in node.get("content") or []:
            for m in c.get("marks") or []:
                try:
                    height = float((m.get("attrs") or {}).get("lineHeight") or 0)
                except (TypeError, ValueError):
                    height = 0
                if m.get("type") == "textStyle" and 0.5 <= height <= 5:
                    p.paragraph_format.line_spacing = height
            self.run(p, c)

    # ── lists ──
    def numbering(self, style: str, start: int = 1, fmt: str = "", sign: str = "") -> int:
        """A new numbering for each list with its own start, numbers or sign."""
        root = self.d.part.numbering_part.element
        base = self.d.styles[style].element.pPr.numPr.numId.val
        abstract = next(n.abstractNumId.val for n in root.num_lst if n.numId == base)
        num = root.add_num(abstract)
        over = num.add_lvlOverride(ilvl=0)
        if not sign:
            over.add_startOverride(start)
        if fmt or sign:
            left = 360 * (int(style[-1]) if style[-1].isdigit() else 1)
            over.append(parse_xml(
                f'<w:lvl xmlns:w="{W}" w:ilvl="0"><w:start w:val="{start}"/><w:numFmt w:val="{fmt or "bullet"}"/>'
                f'<w:lvlText w:val="{sign or "%1."}"/><w:lvlJc w:val="left"/>'
                f'<w:pPr><w:ind w:left="{left}" w:hanging="360"/></w:pPr></w:lvl>'))
        return num.numId

    def list(self, box, node: dict, depth: int) -> None:
        level = min(depth, 2)
        suffix = f" {level + 1}" if level else ""
        ordered = node.get("type") == "orderedList"
        style = ("List Number" if ordered else "List Bullet") + suffix
        attrs = node.get("attrs") or {}
        sign = SIGNS.get(str(attrs.get("sign") or ""), "") if node.get("type") == "bulletList" else ""
        num = (self.numbering(style, int(_number(attrs.get("start"), 0, 9999) or 1), NUMBERS.get(attrs.get("type"), ""))
               if ordered else self.numbering(style, sign=sign) if sign else None)
        for item in node.get("content") or []:
            for i, child in enumerate(item.get("content") or []):
                if child.get("type") in ("bulletList", "orderedList", "taskList"):
                    self.list(box, child, depth + 1)
                elif child.get("type") != "paragraph":
                    self.block(box, child)
                else:
                    if node.get("type") == "taskList":
                        p = box.add_paragraph()
                        p.paragraph_format.left_indent = Mm(6 * (depth + 1))
                        if i == 0:
                            p.paragraph_format.first_line_indent = Mm(-6)
                            p.add_run("\u2612 " if (item.get("attrs") or {}).get("checked") else "\u2610 ")
                    else:
                        p = box.add_paragraph(style=style if i == 0 else f"List Continue{suffix}")
                        if num and i == 0:
                            props = p._p.get_or_add_pPr().get_or_add_numPr()
                            props.get_or_add_ilvl().val = 0
                            props.get_or_add_numId().val = num
                    self.text(p, child)

    # ── blocks ──
    def picture(self, box, node: dict) -> None:
        attrs = node.get("attrs") or {}
        found = self.ctx.read(str(attrs.get("src") or ""))
        p = box.add_paragraph()
        if not found:
            p.add_run(f"[{CONTROL.sub('', str(attrs.get('alt') or 'image'))}]")
            return
        data, mime = found
        if mime == "image/webp":                         # Word does not read WebP
            from PIL import Image
            out = io.BytesIO()
            Image.open(io.BytesIO(data)).convert("RGBA").save(out, "PNG")
            data = out.getvalue()
        shape = p.add_run().add_picture(io.BytesIO(data))
        section = self.d.sections[0]
        room = section.page_width - section.left_margin - section.right_margin
        try:
            wanted = int(float(attrs.get("width") or 0) * PX) or shape.width
        except (TypeError, ValueError):
            wanted = shape.width
        width = min(wanted, room)
        shape.height = max(1, int(shape.height * width / shape.width))
        shape.width = width

    def table(self, box, node: dict) -> None:
        rows = node.get("content") or []
        # Place every cell on the grid first: a merged cell pushes the following ones.
        taken: dict[tuple[int, int], bool] = {}
        placed = []
        for r, row in enumerate(rows):
            c = 0
            for cell in row.get("content") or []:
                while (r, c) in taken:
                    c += 1
                a = cell.get("attrs") or {}
                cs = max(1, int(a.get("colspan") or 1))
                rs = min(max(1, int(a.get("rowspan") or 1)), len(rows) - r)
                taken |= {(r + y, c + x): True for y in range(rs) for x in range(cs)}
                placed.append((r, c, rs, cs, cell))
                c += cs
        if not placed:
            return
        width = max(x for _y, x in taken) + 1
        t = box.add_table(len(rows), width)
        t.style = "Table Grid"
        for r, c, rs, cs, cell in placed:
            target = t.cell(r, c)
            if rs > 1 or cs > 1:
                target = target.merge(t.cell(r + rs - 1, c + cs - 1))
            first = target.paragraphs[0]
            for block in cell.get("content") or []:
                self.block(target, block)
            if len(target.paragraphs) > 1:               # the empty paragraph every new cell starts with
                first._p.getparent().remove(first._p)
            header = cell.get("type") == "tableHeader"
            if fill := rgb((cell.get("attrs") or {}).get("bg")) or ("E8EDF4" if header else None):
                _shade(target._tc.get_or_add_tcPr(), fill)
            if header:
                for p in target.paragraphs:
                    for run in p.runs:
                        run.bold = True
        if hasattr(box, "add_section"):
            box.add_paragraph()                          # Word joins two tables that touch each other

    def block(self, box, node: dict, quote: bool = False) -> None:
        kind = node.get("type")
        if kind == "heading":
            self.text(box.add_paragraph(style=f"Heading {min(4, int((node.get('attrs') or {}).get('level') or 1))}"),
                      node)
        elif kind == "paragraph":
            look = {"title": "Title", "subtitle": "Subtitle"}.get((node.get("attrs") or {}).get("look"))
            self.text(box.add_paragraph(style="Quote" if quote else look), node)
        elif kind == "toc":
            self.contents(box)
        elif kind in ("bulletList", "orderedList", "taskList"):
            self.list(box, node, 0)
        elif kind == "blockquote":
            for c in node.get("content") or []:
                self.block(box, c, quote=True)
        elif kind == "codeBlock":
            p = box.add_paragraph()
            lines = "".join(c.get("text", "") for c in node.get("content") or []).split("\n")
            for i, line in enumerate(lines):
                r = p.add_run(CONTROL.sub("", line))
                r.font.name = "Courier New"
                if i < len(lines) - 1:
                    r.add_break()
        elif kind == "image":
            self.picture(box, node)
        elif kind == "table":
            self.table(box, node)
        elif kind == "pageBreak":
            box.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        elif kind == "horizontalRule":
            p = box.add_paragraph()
            borders, line = OxmlElement("w:pBdr"), OxmlElement("w:bottom")
            for k, v in (("val", "single"), ("sz", "6"), ("space", "1"), ("color", "9AA4B5")):
                line.set(qn(f"w:{k}"), v)
            borders.append(line)
            p._p.get_or_add_pPr().append(borders)
        else:
            for c in node.get("content") or []:
                self.block(box, c)

    def contents(self, box) -> None:
        """Table of contents: a Word field, already filled with the headings."""
        heads = self.heads or [(1, "")]
        for i, (level, label) in enumerate(heads):
            p = box.add_paragraph()
            p.paragraph_format.left_indent = Mm(6 * (level - 1))
            p.paragraph_format.space_after = Pt(2)
            if i == 0:
                _field(p, 'TOC \\o "1-4" \\h \\z \\u', label)
                last = p._p[-1]                            # the end of the field goes after the last line
                p._p.remove(last)
            else:
                p.add_run(label)
            if i == len(heads) - 1:
                p._p.append(last)

    def close(self) -> None:
        """Footnotes are a part of their own in the file."""
        if not self.notes:
            return
        def note(i: int, inner: str, kind: str = "") -> str:
            return f'<w:footnote w:id="{i}"{kind}><w:p>{inner}</w:p></w:footnote>'
        body = (note(-1, "<w:r><w:separator/></w:r>", ' w:type="separator"')
                + note(0, "<w:r><w:continuationSeparator/></w:r>", ' w:type="continuationSeparator"')
                + "".join(note(i, '<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:footnoteRef/></w:r>'
                                  f'<w:r><w:t xml:space="preserve"> {escape(n)}</w:t></w:r>')
                          for i, n in enumerate(self.notes, 1)))
        xml = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:footnotes xmlns:w="{W}">{body}</w:footnotes>'
        part = Part(PackURI("/word/footnotes.xml"), FOOT_TYPE, xml.encode("utf-8"), self.d.part.package)
        self.d.part.relate_to(part, FOOT)

    def watermark(self, section, text: str) -> None:
        p = section.header.paragraphs[0]
        p.add_run()._r.append(parse_xml(
            f'<w:pict xmlns:w="{W}" xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:'
            'office"><v:shapetype id="_x0000_t136" coordsize="21600,21600" o:spt="136" adj="10800" '
            'path="m@7,l@8,m@5,21600l@6,21600e"><v:path textpathok="t" o:connecttype="rect"/>'
            '<v:textpath on="t" fitshape="t"/></v:shapetype><v:shape id="OmniWatermark" type="#_x0000_t136" '
            'style="position:absolute;margin-left:0;margin-top:0;width:440pt;height:110pt;rotation:315;z-index:-251658752;'
            'mso-position-horizontal:center;mso-position-horizontal-relative:margin;mso-position-vertical:center;'
            'mso-position-vertical-relative:margin" o:allowincell="f" fillcolor="#c9ced6" stroked="f">'
            f'<v:fill opacity=".5"/>'
            f'<v:textpath style="font-family:Calibri" string="{escape(text, {chr(34): "&quot;"})}"/>'
            "</v:shape></w:pict>"))

    def page(self, page: dict) -> None:
        section = self.d.sections[0]
        w, h = SIZES.get(page.get("size"), SIZES["A4"])
        if page.get("orientation") == "landscape":
            w, h, section.orientation = h, w, WD_ORIENT.LANDSCAPE
        section.page_width, section.page_height = Mm(w), Mm(h)
        try:
            margin = min(60, max(5, float(page.get("margin") or 25)))
        except (TypeError, ValueError):
            margin = 25
        for side in ("left", "right", "top", "bottom"):
            setattr(section, f"{side}_margin", Mm(margin))
        for part in ("header", "footer"):
            text = CONTROL.sub("", str(page.get(part) or ""))
            if text or page.get("numbers") == part:
                p = getattr(section, part).paragraphs[0]
                p.text, p.alignment = text, WD_ALIGN_PARAGRAPH.CENTER
                if page.get("numbers") == part:
                    if text:
                        p.add_run("  ")
                    _field(p, "PAGE")
        columns = int(_number(page.get("columns"), 1, 3) or 1)
        if columns > 1:
            cols = section._sectPr.find(qn("w:cols"))
            if cols is None:
                cols = OxmlElement("w:cols")
                section._sectPr.append(cols)
            cols.set(qn("w:num"), str(columns))
            cols.set(qn("w:space"), "708")
        if text := CONTROL.sub("", str(page.get("watermark") or ""))[:40]:
            self.watermark(section, text)
        if color := rgb(page.get("color")):
            back = OxmlElement("w:background")
            back.set(qn("w:color"), color)
            self.d.element.insert(0, back)
            self.d.settings.element.insert(0, OxmlElement("w:displayBackgroundShape"))


def dump(content: dict, ctx, title: str) -> bytes:
    w = Writer(ctx, title)
    w.page(content.get("page") or {})
    nodes = content.get("content") or []
    w.heads = [(min(4, int((n.get("attrs") or {}).get("level") or 1)), CONTROL.sub("", inline_text(n)))
               for n in nodes if n.get("type") == "heading"]
    for node in nodes:
        w.block(w.d, node)
    w.close()
    out = io.BytesIO()
    w.d.save(out)
    return out.getvalue()
