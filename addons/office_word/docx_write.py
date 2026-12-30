"""Content of the Word editor → .docx file (python-docx)."""
from __future__ import annotations

import io
import re

from docx import Document as Docx
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

SIZES = {"A4": (210, 297), "A5": (148, 210), "Letter": (216, 279)}
ALIGN = {"center": WD_ALIGN_PARAGRAPH.CENTER, "right": WD_ALIGN_PARAGRAPH.RIGHT, "justify": WD_ALIGN_PARAGRAPH.JUSTIFY}
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
PX = 9525                                                # EMU per CSS pixel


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

    # ── text ──
    def run(self, p, node: dict, parent=None) -> None:
        kind = node.get("type")
        if kind == "hardBreak":
            p.add_run().add_break()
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
        if re.match(r"(https?://|mailto:)", href, re.I):
            link = OxmlElement("w:hyperlink")
            link.set(qn("r:id"), p.part.relate_to(href, RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
            if not color:
                f.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
            f.underline = True
            p._p.append(link)
            link.append(r._r)

    def text(self, p, node: dict) -> None:
        attrs = node.get("attrs") or {}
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
    def numbering(self, style: str) -> int:
        """A new numbering for each ordered list: it starts again at 1."""
        root = self.d.part.numbering_part.element
        base = self.d.styles[style].element.pPr.numPr.numId.val
        abstract = next(n.abstractNumId.val for n in root.num_lst if n.numId == base)
        num = root.add_num(abstract)
        num.add_lvlOverride(ilvl=0).add_startOverride(1)
        return num.numId

    def list(self, box, node: dict, depth: int) -> None:
        level = min(depth, 2)
        suffix = f" {level + 1}" if level else ""
        ordered = node.get("type") == "orderedList"
        style = ("List Number" if ordered else "List Bullet") + suffix
        num = self.numbering(style) if ordered else None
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
            if cell.get("type") == "tableHeader":
                _shade(target._tc.get_or_add_tcPr(), "E8EDF4")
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
            self.text(box.add_paragraph(style="Quote" if quote else None), node)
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
            if text := CONTROL.sub("", str(page.get(part) or "")):
                p = getattr(section, part).paragraphs[0]
                p.text, p.alignment = text, WD_ALIGN_PARAGRAPH.CENTER


def dump(content: dict, ctx, title: str) -> bytes:
    w = Writer(ctx, title)
    w.page(content.get("page") or {})
    for node in content.get("content") or []:
        w.block(w.d, node)
    out = io.BytesIO()
    w.d.save(out)
    return out.getvalue()
