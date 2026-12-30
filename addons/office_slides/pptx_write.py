"""Content of the presentation editor → .pptx file (python-pptx). Texts, tables and charts stay editable."""
from __future__ import annotations

import io
import re

from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Emu, Pt

from . import deck

PX = 9525                                                # EMU per pixel: 1280 px make a 13.33 inch slide
PPTX = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
ALIGN = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT, "justify": PP_ALIGN.JUSTIFY}
ANCHOR = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE, "bottom": MSO_ANCHOR.BOTTOM}
SHAPE = {k: MSO_SHAPE.from_xml(v) for k, v in deck.SHAPES.items() if k != "line"}
CHART = {"bar": XL_CHART_TYPE.COLUMN_CLUSTERED, "stack": XL_CHART_TYPE.COLUMN_STACKED,
         "hbar": XL_CHART_TYPE.BAR_CLUSTERED, "line": XL_CHART_TYPE.LINE_MARKERS, "area": XL_CHART_TYPE.AREA,
         "scatter": XL_CHART_TYPE.XY_SCATTER, "pie": XL_CHART_TYPE.PIE, "donut": XL_CHART_TYPE.DOUGHNUT}
TRANSITION = {"fade": "<p:fade/>", "push": '<p:push dir="l"/>', "wipe": '<p:wipe dir="r"/>', "zoom": "<p:zoom/>"}
DASH = {"dash": "dash", "dot": "sysDot"}
NUMBER = "omni-number"                                   # box holding the number of the slide, known by the reader
SERIES = ["257DE0", "F47230", "00B894", "F2A600", "EE7FAC", "008A17", "6A4CE2", "EC4647"]


def _hex(value) -> str | None:
    v = str(value or "").strip().lower()
    if re.fullmatch(r"#[0-9a-f]{6}", v):
        return v[1:].upper()
    if m := re.match(r"rgba?\((\d+)[ ,]+(\d+)[ ,]+(\d+)", v):
        return "".join(f"{min(255, int(c)):02X}" for c in m.groups())
    return None


def number(text) -> float | None:
    raw = re.sub(r"[\s\u00a0\u202f]", "", str(text or ""))
    m = re.fullmatch(r"[-+]?\d+([.,]\d+)?%?", raw)
    if not m:
        return None
    v = float(raw.rstrip("%").replace(",", "."))
    return v / 100 if raw.endswith("%") else v


class Writer:
    def __init__(self, content: dict, ctx, title: str):
        self.content, self.ctx, self.theme = content, ctx, deck.theme(content)
        self.p = Presentation()
        self.p.slide_width, self.p.slide_height = Emu(deck.W * PX), Emu(deck.H * PX)
        self.p.core_properties.title = title[:250]
        self.p.core_properties.author = ""
        self.layout = self.p.slide_layouts[6]            # blank

    def color(self, value) -> RGBColor | None:
        v = deck.ink(value, self.theme)
        return RGBColor.from_string(v) if v else None

    # ── text ──
    def runs(self, p, node: dict, base: dict) -> None:
        for c in node.get("content") or []:
            if c.get("type") == "hardBreak":
                p.add_line_break()
                continue
            if c.get("type") in ("chip", "equation", "footnote"):
                c = {"type": "text", "text": rt_text(c), "marks": c.get("marks")}
            if c.get("type") != "text":
                self.runs(p, c, base)
                continue
            marks = {m.get("type"): m.get("attrs") or {} for m in c.get("marks") or []}
            style = marks.get("textStyle", {})
            r = p.add_run()
            r.text = CONTROL.sub("", c.get("text", ""))
            f = r.font
            f.name = str(style.get("fontFamily") or base["font"]).split(",")[0].strip("\"' ")[:60]
            size = re.fullmatch(r"([\d.]+)(pt|px)?", str(style.get("fontSize") or ""))
            f.size = Pt(max(1, min(400, float(size[1]) * (0.75 if size[2] == "px" else 1) if size else base["size"])))
            f.bold = True if "bold" in marks or base["bold"] else None
            f.italic = True if "italic" in marks else None
            f.underline = True if "underline" in marks else None
            if "strike" in marks:
                r._r.get_or_add_rPr().set("strike", "sngStrike")
            if "code" in marks:
                f.name = "Courier New"
            own = _hex(style.get("color"))
            color = RGBColor.from_string(own) if own else base["color"]
            if color is not None:
                f.color.rgb = color
            if "subscript" in marks or "superscript" in marks:
                r._r.get_or_add_rPr().set("baseline", "-25000" if "subscript" in marks else "30000")
            if light := _hex(marks.get("highlight", {}).get("color")) or ("FFF2A8" if "highlight" in marks else None):
                self.highlight(r._r.get_or_add_rPr(), light)
            href = str(marks.get("link", {}).get("href") or "")
            if re.match(r"(https?://|mailto:)", href, re.I):
                r.hyperlink.address = href

    @staticmethod
    def highlight(props, color: str) -> None:
        """The schema wants it after the fill and before the font."""
        el = parse_xml(f'<a:highlight {nsdecls("a")}><a:srgbClr val="{color}"/></a:highlight>')
        after = [c for c in props if c.tag in (qn("a:ln"), qn("a:noFill"), qn("a:solidFill"), qn("a:effectLst"))]
        if after:
            after[-1].addnext(el)
        else:
            props.insert(0, el)

    def paragraph(self, tf, state: dict, node: dict, base: dict, bullet: str | None = None, depth: int = 0) -> None:
        p = tf.add_paragraph() if state["used"] else tf.paragraphs[0]
        if state["used"]:
            p.space_before = Pt(base["size"] * 0.4)
        state["used"] = True
        align = (node.get("attrs") or {}).get("textAlign") or base["align"]
        if align in ALIGN:
            p.alignment = ALIGN[align]
        attrs = node.get("attrs") or {}
        if attrs.get("before"):
            p.space_before = Pt(min(72, float(attrs["before"])))
        if attrs.get("after"):
            p.space_after = Pt(min(72, float(attrs["after"])))
        if height := line_height(node):
            p.line_spacing = height
        props = p._p.get_or_add_pPr()
        if attrs.get("indent") and not bullet:
            props.set("marL", str(round(min(12, attrs["indent"]) * 2.5 * base["size"] * 12700)))
        if bullet:
            indent = round(base["size"] * 1.2 * 12700)
            props.set("marL", str(indent * (depth + 1)))
            props.set("indent", str(-indent))
            if depth:
                p.level = min(depth, 8)
            el = props.makeelement(qn("a:buAutoNum" if bullet == "1" else "a:buChar"),
                                   {"type": "arabicPeriod"} if bullet == "1" else {"char": bullet})
            props.append(el)
        self.runs(p, node, base)

    def blocks(self, tf, state: dict, nodes: list[dict], base: dict, depth: int = -1) -> None:
        for n in nodes:
            kind = n.get("type")
            if kind in ("bulletList", "orderedList", "taskList"):
                for item in n.get("content") or []:
                    sign = "•" if kind == "bulletList" else "1" if kind == "orderedList" else (
                        "☑" if (item.get("attrs") or {}).get("checked") else "☐")
                    for i, c in enumerate(item.get("content") or []):
                        if (c.get("type") or "").endswith("List"):
                            self.blocks(tf, state, [c], base, depth + 1)
                        else:
                            self.paragraph(tf, state, c, base, sign if i == 0 else None, depth + 1)
            elif kind in ("paragraph", "heading", "codeBlock"):
                self.paragraph(tf, state, n, {**base, "bold": True} if kind == "heading" else base)
            elif kind == "blockquote":
                self.blocks(tf, state, n.get("content") or [], base, depth)

    def base(self, e: dict) -> dict:
        title = e.get("role") == "title"
        return {"size": e.get("size") or 18, "bold": title, "font": self.theme["title" if title else "body"],
                "color": self.color(e.get("color") or "text"), "align": "center" if e["type"] == "shape" else None}

    def fill_text(self, tf, e: dict, nodes: list[dict]) -> None:
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Emu(14 * PX)
        tf.margin_top = tf.margin_bottom = Emu(10 * PX)
        tf.vertical_anchor = ANCHOR.get(e.get("valign"), MSO_ANCHOR.TOP)
        self.blocks(tf, {"used": False}, nodes, self.base(e))

    # ── elements ──
    def add(self, slide, e: dict) -> None:
        box = [Emu(round(e[k] * PX)) for k in "xywh"]
        kind = e["type"]
        shape = None
        if kind == "image":
            found = self.ctx.read(e.get("src")) if self.ctx else None
            if not found:
                return
            try:
                shape = slide.shapes.add_picture(io.BytesIO(self.picture(*found)), *box)
            except Exception:                            # noqa: BLE001 — an unreadable picture does not lose the file
                return
            self.frame(shape, e)
            if e.get("alt"):
                shape._element.nvPicPr.cNvPr.set("descr", str(e["alt"])[:200])
        elif kind == "chart":
            self.chart(slide, e, box)
            return
        elif kind == "shape" and e.get("shape") == "line":
            middle = Emu(round((e["y"] + e["h"] / 2) * PX))
            shape = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, box[0], middle, Emu(box[0] + box[2]), middle)
            shape.line.color.rgb = self.color(e.get("stroke") or e.get("fill") or "text")
            shape.line.width = Emu(round((e.get("sw") or max(2, min(e["h"], 12))) * PX))
            self.finish(shape, e)
            if e.get("rot"):                             # python-pptx has no rotation for a line
                shape._element.spPr.find(qn("a:xfrm")).set("rot", str(round(e["rot"] % 360 * 60000)))
            return
        else:
            nodes = (e.get("doc") or {}).get("content") or []
            tables = [n for n in nodes if n.get("type") == "table"]
            rest = [n for n in nodes if n.get("type") != "table"]
            if kind == "shape":
                shape = slide.shapes.add_shape(SHAPE.get(e.get("shape"), MSO_SHAPE.RECTANGLE), *box)
                shape.shadow.inherit = False
                if e.get("alt"):
                    shape._element.nvSpPr.cNvPr.set("descr", str(e["alt"])[:200])
            elif not tables or any(rt_text(n) for n in rest):
                shape = slide.shapes.add_textbox(*box)
            if shape is not None:
                self.paint(shape, e)
                self.fill_text(shape.text_frame, e, rest)
            for t in tables:
                self.table(slide, e, t, box)
        if shape is not None:
            self.finish(shape, e)
            if e.get("rot"):
                shape.rotation = float(e["rot"])

    def paint(self, shape, e: dict) -> None:
        fill, line = self.color(e.get("fill")), self.color(e.get("stroke"))
        if fill is not None:
            shape.fill.solid()
            shape.fill.fore_color.rgb = fill
        elif e["type"] == "shape":
            shape.fill.background()
        if line is not None:
            shape.line.color.rgb = line
            shape.line.width = Emu(round((e.get("sw") or 3) * PX))
        elif e["type"] == "shape":
            shape.line.fill.background()

    @staticmethod
    def finish(shape, e: dict) -> None:
        """Opacity, outline style, arrows, mirror, shadow and corrections of a picture."""
        props = shape._element.spPr
        xfrm, ln = props.find(qn("a:xfrm")), props.find(qn("a:ln"))
        for key, name in (("flipX", "flipH"), ("flipY", "flipV")):
            if e.get(key) and xfrm is not None:
                xfrm.set(name, "1")
        amount = None if e.get("alpha") is None else str(round(e["alpha"] * 1000))
        if ln is not None:
            if e.get("dash"):
                for old in ln.findall(qn("a:prstDash")):
                    ln.remove(old)
                fill = ln.find(qn("a:solidFill"))
                dash = parse_xml(f'<a:prstDash {nsdecls("a")} val="{DASH[e["dash"]]}"/>')
                if fill is not None:
                    fill.addnext(dash)
                else:
                    ln.append(dash)
            if e.get("heads"):
                if e["heads"] == 2:
                    ln.append(parse_xml(f'<a:headEnd {nsdecls("a")} type="triangle"/>'))
                ln.append(parse_xml(f'<a:tailEnd {nsdecls("a")} type="triangle"/>'))
        if amount and e["type"] != "image":
            for box in (props, ln):
                color = box.find(f"{qn('a:solidFill')}/{qn('a:srgbClr')}") if box is not None else None
                if color is not None:
                    color.append(parse_xml(f'<a:alpha {nsdecls("a")} val="{amount}"/>'))
        if e["type"] == "image":
            blip = shape._element.find(f".//{qn('a:blip')}")
            effects = [f'<a:alphaModFix {nsdecls("a")} amt="{amount}"/>'] if amount else []
            if e.get("gray"):
                effects.append(f"<a:grayscl {nsdecls('a')}/>")
            if e.get("bright") or e.get("contrast"):
                effects.append(f'<a:lum {nsdecls("a")} bright="{round((e.get("bright") or 0) * 1000)}" '
                               f'contrast="{round((e.get("contrast") or 0) * 1000)}"/>')
            for i, raw in enumerate(effects):
                blip.insert(i, parse_xml(raw))
        if e.get("shadow"):
            for old in props.findall(qn("a:effectLst")):
                props.remove(old)
            el = parse_xml(f'<a:effectLst {nsdecls("a")}><a:outerShdw blurRad="101600" dist="50800" dir="5400000" '
                           'algn="t" rotWithShape="0"><a:srgbClr val="000000"><a:alpha val="35000"/></a:srgbClr>'
                           "</a:outerShdw></a:effectLst>")
            if ln is not None:
                ln.addnext(el)
            else:
                props.append(el)

    @staticmethod
    def picture(data: bytes, mime: str) -> bytes:
        if mime != "image/webp":
            return data
        from PIL import Image  # PowerPoint does not read WebP everywhere
        out = io.BytesIO()
        Image.open(io.BytesIO(data)).save(out, "PNG")
        return out.getvalue()

    def frame(self, shape, e: dict) -> None:
        """The editor shows the whole picture, centred in its box, unless it is cropped or fills the box."""
        w, h = shape.image.size
        if e.get("mask"):
            shape.auto_shape_type = SHAPE[e["mask"]]
        if (line := self.color(e.get("stroke"))) is not None:
            shape.line.color.rgb = line
            shape.line.width = Emu(round((e.get("sw") or 3) * PX))
        if e.get("crop"):
            shape.crop_left, shape.crop_top, shape.crop_right, shape.crop_bottom = (float(v) for v in e["crop"])
            return
        if e.get("fit") == "cover":
            wanted, own = e["w"] / e["h"], w / h
            if own > wanted:
                shape.crop_left = shape.crop_right = (1 - wanted / own) / 2
            else:
                shape.crop_top = shape.crop_bottom = (1 - own / wanted) / 2
            return
        k = min(e["w"] / w, e["h"] / h)
        w, h = w * k, h * k
        shape.left = Emu(round((e["x"] + (e["w"] - w) / 2) * PX))
        shape.top = Emu(round((e["y"] + (e["h"] - h) / 2) * PX))
        shape.width, shape.height = Emu(round(w * PX)), Emu(round(h * PX))

    def table(self, slide, e: dict, node: dict, box: list) -> None:
        rows = [r.get("content") or [] for r in node.get("content") or []]
        cols = max((sum((c.get("attrs") or {}).get("colspan") or 1 for c in r) for r in rows), default=0)
        if not cols or cols > 60:
            return
        x, y, w, _h = box
        height = Emu(round((e.get("size") or 18) * 12700 * 1.9))
        t = slide.shapes.add_table(len(rows), cols, x, y, w, Emu(height * len(rows))).table
        taken: set[tuple[int, int]] = set()
        for r, cells in enumerate(rows):
            c = 0
            for cell in cells:
                while (r, c) in taken:
                    c += 1
                if c >= cols:
                    break
                attrs = cell.get("attrs") or {}
                r2 = min(len(rows), r + (attrs.get("rowspan") or 1))
                c2 = min(cols, c + (attrs.get("colspan") or 1))
                taken |= {(i, j) for i in range(r, r2) for j in range(c, c2)}
                if (r2, c2) != (r + 1, c + 1):
                    t.cell(r, c).merge(t.cell(r2 - 1, c2 - 1))
                out = t.cell(r, c)
                head = cell.get("type") == "tableHeader"
                own = _hex(attrs.get("bg"))
                out.fill.solid()
                out.fill.fore_color.rgb = RGBColor.from_string(own) if own else self.color("accent" if head else "back")
                base = {**self.base(e), "bold": head}
                if head:
                    base["color"] = self.color("back")
                self.blocks(out.text_frame, {"used": False}, cell.get("content") or [], base)
                c = c2

    def chart(self, slide, e: dict, box: list) -> None:
        spec = e.get("chart") or {}
        head, *rows = [[str(c) for c in r] for r in spec.get("rows") or [[]]]
        names = head[1:9]
        kind = spec.get("type") if spec.get("type") in CHART else "bar"
        round_one = kind in ("pie", "donut")
        if round_one:
            names = names[:1]
        if not rows or not names:
            return
        data = XyChartData() if kind == "scatter" else CategoryChartData()
        if kind == "scatter":
            for i, name in enumerate(names):
                series = data.add_series(CONTROL.sub("", name))
                for r in rows:
                    a, b = number(r[0]) if r else None, number(r[i + 1]) if len(r) > i + 1 else None
                    if a is not None and b is not None:
                        series.add_data_point(a, b)
        else:
            data.categories = [CONTROL.sub("", r[0]) if r else "" for r in rows]
            for i, name in enumerate(names):
                data.add_series(CONTROL.sub("", name), [number(r[i + 1]) if len(r) > i + 1 else None for r in rows])
        chart = slide.shapes.add_chart(CHART[kind], *box, data).chart
        chart.has_title = False
        chart.has_legend = len(names) > 1 or round_one
        if chart.has_legend:
            chart.legend.position, chart.legend.include_in_layout = XL_LEGEND_POSITION.BOTTOM, False
        chart.font.size = Pt(12)
        chart.font.color.rgb = self.color("text")
        for i, s in enumerate(chart.plots[0].series):
            if round_one:
                for k in range(len(rows)):
                    s.points[k].format.fill.solid()
                    s.points[k].format.fill.fore_color.rgb = RGBColor.from_string(SERIES[k % 8])
            elif kind == "line":
                s.format.line.color.rgb = RGBColor.from_string(SERIES[i])
                s.smooth = False
            elif kind == "scatter":
                s.format.line.fill.background()
                s.marker.format.fill.solid()
                s.marker.format.fill.fore_color.rgb = RGBColor.from_string(SERIES[i])
            else:
                s.format.fill.solid()
                s.format.fill.fore_color.rgb = RGBColor.from_string(SERIES[i])

    def number(self, slide) -> None:
        """The number of the slide, a field that PowerPoint keeps up to date."""
        box = slide.shapes.add_textbox(Emu(1100 * PX), Emu(672 * PX), Emu(150 * PX), Emu(36 * PX))
        box.name = NUMBER
        p = box.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.RIGHT
        color = deck.ink("soft", self.theme)
        n = len(self.p.slides)
        p._p.append(parse_xml(f'<a:fld {nsdecls("a")} id="{{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}}" type="slidenum">'
                              f'<a:rPr lang="fr-FR" sz="1400"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
                              f"</a:rPr><a:t>{n}</a:t></a:fld>"))

    def save(self) -> bytes:
        for s in self.content["slides"]:
            slide = self.p.slides.add_slide(self.layout)
            slide.background.fill.solid()
            slide.background.fill.fore_color.rgb = self.color(s.get("bg") or "back") or self.color("back")
            for e in sorted(s["elements"], key=lambda e: e.get("z") or 0):
                self.add(slide, e)
            if self.content.get("numbers"):
                self.number(slide)
            if s.get("skip"):
                slide._element.set("show", "0")
            if s.get("trans") in TRANSITION:
                el = parse_xml(f'<p:transition {nsdecls("p")} spd="med">{TRANSITION[s["trans"]]}</p:transition>')
                mark = slide._element.find(qn("p:clrMapOvr"))
                if mark is not None:
                    mark.addnext(el)
                else:
                    slide._element.cSld.addnext(el)
            if (s.get("notes") or "").strip():
                slide.notes_slide.notes_text_frame.text = CONTROL.sub("", s["notes"])
        out = io.BytesIO()
        self.p.save(out)
        return out.getvalue()


def line_height(node: dict) -> float | None:
    """The editor keeps it on the text, PowerPoint on the paragraph."""
    for c in node.get("content") or []:
        for m in c.get("marks") or []:
            v = str((m.get("attrs") or {}).get("lineHeight") or "")
            if re.fullmatch(r"\d(\.\d+)?", v) and 0.5 <= float(v) <= 5:
                return float(v)
    return None


def rt_text(node: dict) -> str:
    from modules.office.richtext import to_text
    return to_text(node)


def dump(content: dict, ctx, title: str) -> bytes:
    return Writer(content, ctx, title).save()
