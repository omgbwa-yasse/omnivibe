""".pptx file → content of the presentation editor. What the editor does not draw (diagrams, videos, animations) stays
in the original file, always kept."""
from __future__ import annotations

import io
import re
from math import atan2, degrees, hypot

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE, PP_PLACEHOLDER
from pptx.oxml.ns import qn

from modules.office import richtext as rt

from . import deck

ALIGN = {"ctr": "center", "r": "right", "just": "justify", "l": "left"}
GEOMETRY = {v: k for k, v in deck.SHAPES.items()} | {"straightConnector1": "line", "wedgeRectCallout": "bubble"}
TRANSITION = {"fade": "fade", "push": "push", "cover": "push", "wipe": "wipe", "zoom": "zoom"}
DASH = {"dash": "dash", "sysDash": "dash", "lgDash": "dash", "dashDot": "dash", "sysDot": "dot", "dot": "dot"}
TITLES = {PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE, PP_PLACEHOLDER.VERTICAL_TITLE}
SKIP = {PP_PLACEHOLDER.DATE, PP_PLACEHOLDER.FOOTER, PP_PLACEHOLDER.SLIDE_NUMBER}
SCHEME = {"tx1": "dk1", "tx2": "dk2", "bg1": "lt1", "bg2": "lt2"}
# In this order: the first word found in the name of the kind decides.
CHARTS = {"column_stacked": "stack", "bar_stacked": "stack", "column": "bar", "bar": "hbar", "line": "line",
          "area": "area", "scatter": "scatter", "doughnut": "donut", "pie": "pie"}


class Reader:
    def __init__(self, data: bytes, ctx):
        self.p, self.ctx = Presentation(io.BytesIO(data)), ctx
        # Slides of any size are fitted in the 1280 × 720 one.
        w, h = self.p.slide_width, self.p.slide_height
        self.k = min(deck.W / w, deck.H / h)
        self.dx, self.dy = (deck.W - w * self.k) / 2, (deck.H - h * self.k) / 2
        self.text_scale = self.k * 12700 * 0.75          # points of the file → points of the editor
        self.colors: dict[str, str] = {}

    # ── colours ──
    def load_theme(self, master) -> None:
        self.colors = {"dk1": "000000", "lt1": "FFFFFF"}
        for rel in master.part.rels.values():
            if rel.reltype.endswith("/theme"):
                raw = rel.target_part.blob.decode("utf-8", "replace")
                self.colors |= dict(re.findall(
                    r"<a:(dk1|lt1|dk2|lt2|accent[1-6]|hlink)>\s*"
                    r"<a:(?:srgbClr val|sysClr[^>]*lastClr)=\"([0-9A-Fa-f]{6})\"", raw))

    def color(self, el) -> str | None:
        """First colour under an element (a:solidFill…), with its lighter or darker variation."""
        if el is None:
            return None
        rgb = el.find(qn("a:srgbClr"))
        scheme = el.find(qn("a:schemeClr"))
        node = rgb if rgb is not None else scheme
        if node is None:
            sys_color = el.find(qn("a:sysClr"))
            last = sys_color.get("lastClr") if sys_color is not None else None
            return f"#{last}".lower() if last else None
        base = node.get("val") if rgb is not None else self.colors.get(SCHEME.get(node.get("val"), node.get("val")))
        if not base or not re.fullmatch(r"[0-9A-Fa-f]{6}", base):
            return None
        parts = [int(base[i:i + 2], 16) for i in (0, 2, 4)]
        mod, off = node.find(qn("a:lumMod")), node.find(qn("a:lumOff"))
        if mod is not None:
            parts = [p * int(mod.get("val")) / 100000 for p in parts]
        if off is not None:
            parts = [p + 255 * int(off.get("val")) / 100000 for p in parts]
        return "#" + "".join(f"{max(0, min(255, round(p))):02x}" for p in parts)

    def solid(self, props) -> str | None:
        return self.color(props.find(qn("a:solidFill"))) if props is not None else None

    def background(self, slide) -> str | None:
        for level in (slide, slide.slide_layout, slide.slide_layout.slide_master):
            bg = level._element.find(f".//{qn('p:bg')}")
            if bg is None:
                continue
            found = self.solid(bg.find(qn("p:bgPr")))
            return found or self.color(bg.find(qn("p:bgRef")))
        return None

    # ── text ──
    def runs(self, p, size: float) -> list[dict]:
        out = []
        for el in p._p:
            if el.tag == qn("a:br"):
                out.append({"type": "hardBreak"})
            if el.tag not in (qn("a:r"), qn("a:fld")):
                continue
            t = el.find(qn("a:t"))
            if t is None or not t.text:
                continue
            marks, style, props = [], {}, el.find(qn("a:rPr"))
            if props is not None:
                for name, mark in (("b", "bold"), ("i", "italic")):
                    if props.get(name) in ("1", "true"):
                        marks.append({"type": mark})
                if props.get("u") not in (None, "none"):
                    marks.append({"type": "underline"})
                if props.get("strike") not in (None, "noStrike"):
                    marks.append({"type": "strike"})
                raised = int(props.get("baseline") or 0)
                if raised:
                    marks.append({"type": "superscript" if raised > 0 else "subscript"})
                if light := self.color(props.find(qn("a:highlight"))):
                    marks.append({"type": "highlight", "attrs": {"color": light}})
                if props.get("sz") and abs(int(props.get("sz")) / 100 * self.text_scale - size) > 0.6:
                    style["fontSize"] = f"{round(int(props.get('sz')) / 100 * self.text_scale, 1):g}pt"
                if color := self.solid(props):
                    style["color"] = color
                latin = props.find(qn("a:latin"))
                if latin is not None and not latin.get("typeface", "+").startswith("+"):
                    style["fontFamily"] = latin.get("typeface")[:60]
                link = props.find(qn("a:hlinkClick"))
                if link is not None and (rid := link.get(qn("r:id"))):
                    href = p.part.rels[rid].target_ref if rid in p.part.rels else ""
                    if re.match(r"(https?://|mailto:)", str(href), re.I):
                        marks.append({"type": "link", "attrs": {"href": href}})
            if style:
                marks.append({"type": "textStyle", "attrs": style})
            out.append(rt.text_node(t.text.replace("\x0b", " "), *marks))
        return out

    @staticmethod
    def taller(run: dict, height: float) -> None:
        marks = run.setdefault("marks", [])
        style = next((m for m in marks if m["type"] == "textStyle"), None)
        if style is None:
            marks.append(style := {"type": "textStyle", "attrs": {}})
        style["attrs"]["lineHeight"] = f"{height:.3g}"

    def blocks(self, tf, size: float, bulleted: bool) -> list[dict]:
        out: list[dict] = []
        for p in tf.paragraphs:
            props = p._p.pPr
            attrs = {}
            if props is not None and props.get("algn") in ALIGN:
                attrs["textAlign"] = ALIGN[props.get("algn")]
            height = p.line_spacing if isinstance(p.line_spacing, float) and p.line_spacing != 1 else None
            if height:
                for run in (runs := self.runs(p, size)):
                    if run["type"] == "text":
                        self.taller(run, height)
            else:
                runs = self.runs(p, size)
            para = rt.node("paragraph", runs, **attrs)
            auto = props is not None and props.find(qn("a:buAutoNum")) is not None
            char = props is not None and props.find(qn("a:buChar")) is not None
            none = props is not None and props.find(qn("a:buNone")) is not None
            if not (auto or char or (bulleted and not none)) or not para.get("content"):
                out.append(para)
                continue
            kind, box = "orderedList" if auto else "bulletList", out
            for _ in range(min(p.level, 4)):             # nested in the last item of the list above
                if not box or not box[-1]["type"].endswith("List"):
                    break
                box = box[-1]["content"][-1]["content"]
            if not box or box[-1]["type"] != kind:
                box.append(rt.node(kind, []) | {"content": []})
            box[-1]["content"].append(rt.node("listItem", [para]))
        while len(out) > 1 and out[-1] == {"type": "paragraph"}:
            out.pop()
        return out or [rt.node("paragraph")]

    def size_of(self, shape, default: float) -> float:
        """Size of the first run, else the one inherited from the layout or the master."""
        sizes = [int(r.get("sz")) for r in shape._element.iter(qn("a:rPr")) if r.get("sz")]
        if sizes:
            return round(max(set(sizes), key=sizes.count) / 100 * self.text_scale)
        if shape.is_placeholder:
            kind = shape.placeholder_format
            layout = shape.part.slide_layout if hasattr(shape.part, "slide_layout") else None
            for level in (layout, layout and layout.slide_master):
                for other in (level.placeholders if level is not None else []):
                    same = other.placeholder_format.idx == kind.idx if level is layout else (
                        other.placeholder_format.type == kind.type)
                    found = same and [int(r.get("sz")) for r in other._element.iter(qn("a:defRPr")) if r.get("sz")]
                    if found:
                        return round(found[0] / 100 * self.text_scale)
        return round(default * self.text_scale)

    # ── elements ──
    def box(self, x, y, w, h) -> tuple[int, int, int, int]:
        return (round(x * self.k + self.dx), round(y * self.k + self.dy), max(1, round(w * self.k)),
                max(1, round(h * self.k)))

    def shapes(self, items, move, out: list[dict]) -> None:
        for s in items:
            if s.is_placeholder and s.placeholder_format.type in SKIP or s.name == "omni-number":
                continue
            if s.left is None or s.width is None:
                continue
            x, y, w, h = move(s.left, s.top, s.width, s.height)
            if s.shape_type == MSO_SHAPE_TYPE.GROUP:
                first = len(out)
                self.shapes(s.shapes, self.inside(s, (x, y, w, h)), out)
                key = deck.new_id()
                for e in out[first:]:                    # the outermost group wins: the editor has one level
                    e["grp"] = key
                continue
            try:
                self.one(s, self.box(x, y, w, h), out)
            except (KeyError, ValueError, AttributeError, NotImplementedError, OSError):
                continue                                 # one unreadable drawing does not lose the presentation

    @staticmethod
    def inside(group, box):
        """Coordinates of a group → coordinates of the slide."""
        xfrm = group._element.grpSpPr.find(qn("a:xfrm"))
        off, ext = (xfrm.find(qn("a:chOff")), xfrm.find(qn("a:chExt"))) if xfrm is not None else (None, None)
        if off is None or ext is None:
            return lambda *b: b
        kx = box[2] / (int(ext.get("cx")) or 1)
        ky = box[3] / (int(ext.get("cy")) or 1)
        ox, oy = int(off.get("x")), int(off.get("y"))
        return lambda x, y, w, h: (box[0] + (x - ox) * kx, box[1] + (y - oy) * ky, w * kx, h * ky)

    def one(self, s, box, out: list[dict]) -> None:
        z = len(out)
        rot = {"rot": round(s.rotation)} if getattr(s, "rotation", 0) else {}
        rot |= self.look(s)
        if getattr(s, "has_table", False) and s.has_table:
            out.append(self.table(s, box, z))
            return
        if getattr(s, "has_chart", False) and s.has_chart:
            if chart := self.chart(s.chart):
                out.append(deck.element("chart", box, z, chart=chart))
            return
        blob = getattr(s, "image", None) if s._element.tag == qn("p:pic") else None
        if blob is not None:
            src = self.ctx.add(blob.blob, blob.content_type, s.name or "image")
            alt = s._element.nvPicPr.cNvPr.get("descr") or ""
            crop = [round(max(0.0, v), 4) for v in (s.crop_left, s.crop_top, s.crop_right, s.crop_bottom)]
            if any(v > 0.001 for v in crop) and crop[0] + crop[2] < 1 and crop[1] + crop[3] < 1:
                rot["crop"] = crop
            geometry = s._element.spPr.find(qn("a:prstGeom"))
            prst = geometry.get("prst") if geometry is not None else None
            mask = {"ellipse": "ellipse", "roundRect": "round"}.get(prst)
            if mask:
                rot["mask"] = mask
            if line := self.solid(s._element.spPr.find(qn("a:ln"))):
                rot["stroke"] = line
            out.append(deck.element("image", box, z, src=src, alt=alt[:200], **rot))
            return
        props = s._element.find(qn("p:spPr"))
        fill, line = self.solid(props), None
        ln = props.find(qn("a:ln")) if props is not None else None
        if ln is not None:
            line = self.solid(ln)
        style = s._element.find(qn("p:style"))
        if style is not None:
            if fill is None and (props is None or props.find(qn("a:noFill")) is None):
                ref = style.find(qn("a:fillRef"))
                fill = self.color(ref) if ref is not None and ref.get("idx") != "0" else None
            if line is None and (ln is None or ln.find(qn("a:noFill")) is None):
                ref = style.find(qn("a:lnRef"))
                line = self.color(ref) if ref is not None and ref.get("idx") != "0" else None
        geometry = props.find(qn("a:prstGeom")) if props is not None else None
        shape = GEOMETRY.get(geometry.get("prst")) if geometry is not None else None
        if s._element.tag == qn("p:cxnSp") or shape == "line":
            # A slanting line is, in the editor, a flat one that was turned around its centre.
            across, down = box[2] if box[2] > 1 else 0, box[3] if box[3] > 1 else 0
            xfrm = props.find(qn("a:xfrm")) if props is not None else None
            sides = [xfrm is not None and xfrm.get(k) in ("1", "true") for k in ("flipH", "flipV")]
            long = max(1, round(hypot(across, down)))
            angle = degrees(atan2(-down if sides[1] else down, -across if sides[0] else across))
            angle = round(angle + (int(xfrm.get("rot") or 0) / 60000 if xfrm is not None else 0)) % 360
            middle = (box[0] + across / 2, box[1] + down / 2)
            keep = {k: v for k, v in rot.items() if k in ("alpha", "shadow", "dash", "sw")}
            heads = sum(ln is not None and (el := ln.find(qn(t))) is not None and el.get("type", "none") != "none"
                        for t in ("a:headEnd", "a:tailEnd"))
            only_start = heads == 1 and ln.find(qn("a:headEnd")) is not None and (
                ln.find(qn("a:headEnd")).get("type", "none") != "none")
            if only_start:
                angle = (angle + 180) % 360
            out.append(deck.element("shape", (round(middle[0] - long / 2), round(middle[1]) - 2, long, 4), z,
                                    shape="line",
                                    stroke=line or "text", **keep, **({"heads": heads} if heads else {}),
                                    **({"rot": angle} if angle else {})))
            return
        if not s.has_text_frame:
            return
        text = s.text_frame.text.strip()
        kind = s.placeholder_format.type if s.is_placeholder else None
        title = kind in TITLES
        body = s.is_placeholder and not title and kind != PP_PLACEHOLDER.SUBTITLE
        if not text and not s.is_placeholder and fill is None and line is None:
            return
        size = self.size_of(s, 40 if title else 28 if body else 18)
        painted = fill is not None or line is not None or shape not in (None, "rect")
        anchor = s.text_frame._txBody.bodyPr.get("anchor")
        more = {"size": max(6, min(200, size)),
                "valign": {"ctr": "middle", "b": "bottom", "t": "top"}.get(anchor, "middle" if title else "top"),
                "doc": {"type": "doc", "content": self.blocks(s.text_frame, size, body)}, **rot}
        if title or s.is_placeholder:
            more["role"] = "title" if title else "body"
        alt = s._element.find(f".//{qn('p:cNvPr')}")
        if alt is not None and alt.get("descr"):
            more["alt"] = alt.get("descr")[:200]
        if painted:
            more |= {"shape": shape or "rect"} | ({"fill": fill} if fill else {}) | ({"stroke": line} if line else {})
            font = style.find(qn("a:fontRef")) if style is not None else None
            if font is not None and (color := self.color(font)):
                more["color"] = color
        out.append(deck.element("shape" if painted else "text", box, z, **more))

    def look(self, s) -> dict:
        """Opacity, outline, mirror, shadow and corrections, the opposite of Writer.finish."""
        props = getattr(s._element, "spPr", None)
        if props is None:
            return {}
        out: dict = {}
        xfrm, ln = props.find(qn("a:xfrm")), props.find(qn("a:ln"))
        for name, key in (("flipH", "flipX"), ("flipV", "flipY")):
            if xfrm is not None and xfrm.get(name) in ("1", "true"):
                out[key] = True
        if ln is not None:
            if ln.get("w"):
                out["sw"] = max(1, min(100, round(int(ln.get("w")) * self.k)))
            dash = ln.find(qn("a:prstDash"))
            if dash is not None and DASH.get(dash.get("val")):
                out["dash"] = DASH[dash.get("val")]
        alphas = [a for box in (props, ln) if box is not None
                  for a in box.findall(f"{qn('a:solidFill')}/*/{qn('a:alpha')}")]
        blip = s._element.find(f".//{qn('a:blip')}") if s._element.tag == qn("p:pic") else None
        value = int(alphas[0].get("val")) if alphas else None
        if blip is not None:
            if (fix := blip.find(qn("a:alphaModFix"))) is not None:
                value = int(fix.get("amt") or 100000)
            if blip.find(qn("a:grayscl")) is not None:
                out["gray"] = True
            if (lum := blip.find(qn("a:lum"))) is not None:
                for key in ("bright", "contrast"):
                    if n := round(int(lum.get(key) or 0) / 1000):
                        out[key] = max(-100, min(100, n))
        if value is not None and 0 <= value < 100000:
            out["alpha"] = round(value / 1000)
        if props.find(f"{qn('a:effectLst')}/{qn('a:outerShdw')}") is not None:
            out["shadow"] = True
        return out

    def table(self, s, box, z) -> dict:
        size = self.size_of(s, 18)
        rows = []
        for r, row in enumerate(s.table.rows):
            cells = []
            for c in row.cells:
                if c.is_spanned:
                    continue
                attrs = {"colspan": c.span_width, "rowspan": c.span_height} if c.is_merge_origin else {}
                head = r == 0 and s.table.first_row
                own = self.solid(c._tc.tcPr)
                if own and not head and own != "#ffffff":
                    attrs["bg"] = own
                cells.append(rt.node("tableHeader" if head else "tableCell", self.blocks(c.text_frame, size, False),
                                     **attrs))
            rows.append(rt.node("tableRow", cells))
        return deck.element("text", box, z, size=size, doc={"type": "doc", "content": [rt.node("table", rows)]})

    @staticmethod
    def chart(chart) -> dict | None:
        kind = next((v for k, v in CHARTS.items() if k in chart.chart_type.name.lower()), None)
        plot = chart.plots[0]
        if not kind:
            return None
        series = list(plot.series)[:8]
        rows = [["", *(s.name or "" for s in series)]]
        if kind == "scatter":
            for s in series[:1]:
                xs = [float(v.text) for v in s._element.findall(f"{qn('c:xVal')}//{qn('c:v')}")]
                for i, a in enumerate(xs):
                    values = [t.values[i] if i < len(t.values) else None for t in series]
                    rows.append([text(a), *map(text, values)])
            return {"type": kind, "rows": rows[:61]}
        for i, label in enumerate(plot.categories):
            values = [s.values[i] if i < len(s.values) else None for s in series]
            rows.append([str(label), *map(text, values)])
        return {"type": kind, "rows": rows[:61]}

    def read(self) -> dict:
        slides = []
        first, numbers = "", False
        for s in list(self.p.slides)[:deck.MAX_SLIDES]:
            self.load_theme(s.slide_layout.slide_master)
            elements: list[dict] = []
            self.shapes([x for x in s.slide_layout.shapes if not x.is_placeholder], lambda *b: b, elements)
            self.shapes(s.shapes, lambda *b: b, elements)
            out = deck.slide(elements[:deck.MAX_ELEMENTS])
            back = self.background(s) or "#ffffff"
            out["bg"] = back
            first = first or back
            if s._element.get("show") in ("0", "false"):
                out["skip"] = True
            effect = s._element.find(f".//{qn('p:transition')}")
            for kind in (effect if effect is not None else []):
                if found := TRANSITION.get(str(kind.tag).rsplit("}", 1)[-1]):
                    out["trans"] = found
            numbers = numbers or any(x.name == "omni-number" or x.is_placeholder
                                     and x.placeholder_format.type == PP_PLACEHOLDER.SLIDE_NUMBER for x in s.shapes)
            ink = f"#{self.colors['dk1']}".lower()
            for e in out["elements"]:
                if e.get("doc") and "color" not in e:    # the text colour of the file, not the one of our theme
                    e["color"] = ink
            if s.has_notes_slide and s.notes_slide.notes_text_frame is not None:
                out["notes"] = s.notes_slide.notes_text_frame.text[:5000]
            slides.append(out)
        if not slides:
            raise ValueError("no slide")
        return {"theme": "clear", "slides": slides} | ({"numbers": True} if numbers else {})


def text(v: float | None) -> str:
    return "" if v is None else f"{v:.12g}".replace(".", ",")


def load(data: bytes, ctx) -> dict:
    return Reader(data, ctx).read()
