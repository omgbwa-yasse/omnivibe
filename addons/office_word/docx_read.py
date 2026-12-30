""".docx file → content of the Word editor. What the editor does not know (drawings, fields, text boxes…) is left
out; the original file stays available in the document."""
from __future__ import annotations

import io
import re

from docx import Document as Docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from modules.office.richtext import node, text_node

ALIGN = {WD_ALIGN_PARAGRAPH.CENTER: "center", WD_ALIGN_PARAGRAPH.RIGHT: "right", WD_ALIGN_PARAGRAPH.JUSTIFY: "justify"}
HIGHLIGHT = {"yellow": "#fdf6c3", "green": "#dcf5e3", "cyan": "#d3f1ee", "magenta": "#fce1ef", "blue": "#dbeafe",
             "red": "#fde2e2", "darkYellow": "#fdeccf", "lightGray": "#e3e8ef", "darkGray": "#9aa4b5"}
PX = 9525


class Reader:
    def __init__(self, data: bytes, ctx):
        self.ctx, self.d = ctx, Docx(io.BytesIO(data))
        self.formats = self._numbering()
        self.out: list[dict] = []

    def _numbering(self) -> dict:
        """{numId: {level: « bullet » or « decimal »…}}"""
        try:
            root = self.d.part.numbering_part.element
        except (KeyError, NotImplementedError):
            return {}
        abstract = {}
        for a in root.findall(qn("w:abstractNum")):
            abstract[a.get(qn("w:abstractNumId"))] = {
                int(lv.get(qn("w:ilvl"))): (f.get(qn("w:val")) if (f := lv.find(qn("w:numFmt"))) is not None else "")
                for lv in a.findall(qn("w:lvl"))}
        return {n.get(qn("w:numId")): abstract.get(n.find(qn("w:abstractNumId")).get(qn("w:val")), {})
                for n in root.findall(qn("w:num"))}

    # ── text ──
    def marks(self, run: Run, href: str | None) -> list[dict]:
        out, f, style = [], run.font, {}
        for name, on in (("bold", f.bold), ("italic", f.italic), ("underline", f.underline and not href),
                         ("strike", f.strike)):
            if on:
                out.append({"type": name})
        if f.color is not None and f.color.rgb is not None and not href and str(f.color.rgb) != "000000":
            style["color"] = f"#{str(f.color.rgb).lower()}"
        if f.size:
            style["fontSize"] = f"{f.size.pt:g}pt"
        if f.name:
            style["fontFamily"] = f.name
        if style:
            out.append({"type": "textStyle", "attrs": style})
        props = run._r.rPr
        if props is not None:
            hi, shd = props.find(qn("w:highlight")), props.find(qn("w:shd"))
            color = HIGHLIGHT.get(hi.get(qn("w:val"))) if hi is not None else None
            fill = shd.get(qn("w:fill")) if shd is not None else ""
            if not color and re.fullmatch(r"[0-9A-Fa-f]{6}", fill or "") and fill.upper() != "FFFFFF":
                color = f"#{fill.lower()}"
            if color:
                out.append({"type": "highlight", "attrs": {"color": color}})
        if href:
            out.append({"type": "link", "attrs": {"href": href}})
        return out

    def inline(self, element, p: Paragraph, href: str | None = None) -> list:
        """Texts, line breaks, and the pictures or page breaks met on the way (blocks of their own in the editor)."""
        out: list = []
        for child in element:
            tag = child.tag
            if tag == qn("w:hyperlink"):
                rel = child.get(qn("r:id"))
                target = p.part.rels[rel].target_ref if rel in p.part.rels else ""
                ok = re.match(r"(https?://|mailto:)", target, re.I)
                out += self.inline(child, p, target if ok else None)
            elif tag in (qn("w:ins"), qn("w:smartTag"), qn("w:sdt"), qn("w:sdtContent"), qn("w:fldSimple")):
                out += self.inline(child, p, href)
            elif tag == qn("w:r"):
                run = Run(child, p)
                marks = self.marks(run, href)
                for part in child:
                    if part.tag == qn("w:t") and part.text:
                        out.append(text_node(part.text, *marks))
                    elif part.tag == qn("w:tab"):
                        out.append(text_node("\t", *marks))
                    elif part.tag in (qn("w:br"), qn("w:cr")):
                        out.append(node("pageBreak" if part.get(qn("w:type")) == "page" else "hardBreak"))
                    elif part.tag == qn("w:drawing"):
                        out += self.picture(part, p)
        return out

    def picture(self, drawing, p: Paragraph) -> list[dict]:
        out = []
        for blip in drawing.iter(qn("a:blip")):
            rel = blip.get(qn("r:embed"))
            if rel not in p.part.related_parts:
                continue
            part = p.part.related_parts[rel]
            prop = next(drawing.iter(qn("wp:docPr")), None)
            size = next(drawing.iter(qn("wp:extent")), None)
            alt = (prop.get("descr") or "") if prop is not None else ""
            if part.content_type not in ("image/png", "image/jpeg", "image/gif", "image/webp"):
                continue
            attrs = {"src": self.ctx.add(part.blob, part.content_type, alt or "image"), "alt": alt}
            if size is not None:
                attrs |= {"width": round(int(size.get("cx")) / PX), "height": round(int(size.get("cy")) / PX)}
            out.append(node("image", **attrs))
        return out

    # ── blocks ──
    def list_of(self, p: Paragraph) -> tuple[str, int] | None:
        props = p._p.pPr.numPr if p._p.pPr is not None else None
        style = p.style
        while props is None and style is not None:
            props = style.element.pPr.numPr if style.element.pPr is not None else None
            style = style.base_style
        if props is None or props.numId is None or not props.numId.val:
            return None
        level = props.ilvl.val if props.ilvl is not None else 0
        name = p.style.name or ""
        if m := re.fullmatch(r"List (?:Bullet|Number) (\d)", name):
            level = max(level, int(m[1]) - 1)
        fmt = self.formats.get(str(props.numId.val), {}).get(props.ilvl.val if props.ilvl is not None else 0, "bullet")
        return ("bulletList" if fmt in ("bullet", "none", "") else "orderedList"), min(level, 5)

    def paragraph(self, p: Paragraph, out: list, lists: list) -> None:
        attrs = {"textAlign": ALIGN[p.alignment]} if p.alignment in ALIGN else {}
        name = (p.style.name or "") if p.style is not None else ""
        parts = self.inline(p._p, p)
        pieces: list[list] = [[]]
        blocks: list[dict] = []
        for x in parts:                                  # pictures and page breaks cut the paragraph
            if x["type"] in ("image", "pageBreak"):
                blocks.append((pieces[-1], x))
                pieces.append([])
            else:
                pieces[-1].append(x)
        heading = re.match(r"(?:Heading|Titre) (\d)", name)
        level = 1 if name in ("Title", "Titre") else min(int(heading[1]), 4) if heading else 0
        in_list = None if level else self.list_of(p)

        def add(content: list) -> None:
            if in_list:
                self.list_item(node("paragraph", content, **attrs), in_list, out, lists)
                return
            lists.clear()
            first = content[0].get("text", "") if content else ""
            if first[:1] in "\u2610\u2612\u2611" and first[:1]:
                box = [text_node(first[1:].lstrip(), *content[0].get("marks", []))] if first[1:].strip() else []
                item = node("taskItem", [node("paragraph", box + content[1:])], checked=first[0] != "\u2610")
                if out and out[-1]["type"] == "taskList":
                    out[-1]["content"].append(item)
                else:
                    out.append(node("taskList", [item]))
            elif level:
                out.append(node("heading", content, level=level, **attrs))
            elif name in ("Quote", "Intense Quote", "Citation"):
                out.append(node("blockquote", [node("paragraph", content, **attrs)]))
            else:
                out.append(node("paragraph", content, **attrs))
        for before, block in blocks:
            if before:
                add(before)
            lists.clear()
            out.append(block)
        if pieces[-1] or not blocks:
            add(pieces[-1])

    @staticmethod
    def list_item(para: dict, where: tuple[str, int], out: list, lists: list) -> None:
        """`lists` is the stack of the open lists: a deeper level goes inside the last item."""
        kind, level = where
        del lists[level + 1:]
        if len(lists) == level + 1 and lists[level]["type"] != kind:
            lists.pop()
        while len(lists) <= level:
            new = node(kind)
            new["content"] = []
            if lists:
                if not lists[-1]["content"]:
                    lists[-1]["content"].append(node("listItem", [node("paragraph")]))
                lists[-1]["content"][-1]["content"].append(new)
            else:
                out.append(new)
            lists.append(new)
        lists[level]["content"].append(node("listItem", [para]))

    def table(self, t: Table, out: list) -> None:
        seen, rows = {}, []
        for r, row in enumerate(t.rows):
            cells, col = [], 0
            for cell in row.cells:                       # a merged cell comes back at each place it covers
                if cell._tc in seen:
                    first = seen[cell._tc]
                    if first["row"] == r:
                        first["cs"] += 1
                    elif first["col"] == col:
                        first["rs"] = r - first["row"] + 1
                else:
                    content: list = []
                    self.blocks(cell, content)
                    item = {"row": r, "col": col, "cs": 1, "rs": 1,
                            "node": node("tableCell", content or [node("paragraph")])}
                    seen[cell._tc] = item
                    cells.append(item)
                col += 1
            rows.append(cells)
        header = self._header(t)
        done = []
        for r, cells in enumerate(rows):
            for c in cells:
                c["node"]["attrs"] = {"colspan": c["cs"], "rowspan": c["rs"]}
                if r == 0 and header:
                    c["node"]["type"] = "tableHeader"
            if cells:
                done.append(node("tableRow", [c["node"] for c in cells]))
        if done:
            out.append(node("table", done))

    @staticmethod
    def _header(t: Table) -> bool:
        """The first row is a header when Word says so, or when all its cells are shaded."""
        if not t.rows:
            return False
        first = t.rows[0]
        if first._tr.trPr is not None and first._tr.trPr.find(qn("w:tblHeader")) is not None:
            return True
        return all(c._tc.tcPr is not None and (shd := c._tc.tcPr.find(qn("w:shd"))) is not None
                   and (shd.get(qn("w:fill")) or "auto").upper() not in ("AUTO", "FFFFFF") for c in first.cells)

    def blocks(self, box, out: list) -> None:
        lists: list = []
        for x in box.iter_inner_content():
            if isinstance(x, Table):
                lists.clear()
                self.table(x, out)
            else:
                self.paragraph(x, out, lists)

    def page(self) -> dict:
        s = self.d.sections[0]
        w, h = (round(x.mm) if x else 0 for x in (s.page_width, s.page_height))
        short = min(w, h)
        out = {"size": "A5" if 140 <= short <= 155 else "Letter" if 213 <= short <= 218 else "A4",
               "orientation": "landscape" if w > h else "portrait",
               "margin": min(60, max(5, round(s.left_margin.mm))) if s.left_margin else 25}
        for part in ("header", "footer"):
            text = " ".join(p.text.strip() for p in getattr(s, part).paragraphs if p.text.strip())
            out[part] = text[:200]
        return out


def load(data: bytes, ctx) -> dict:
    r = Reader(data, ctx)
    r.blocks(r.d, r.out)
    while len(r.out) > 1 and r.out[-1] == {"type": "paragraph"}:
        r.out.pop()
    return {"type": "doc", "content": r.out or [node("paragraph")], "page": r.page()}
