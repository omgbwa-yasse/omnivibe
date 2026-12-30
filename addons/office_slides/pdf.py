"""Presentation → PDF/A, one page per slide (modules/office/pdf.py). Same drawing as the editor (slides/view.tsx)."""
from __future__ import annotations

import math
from dataclasses import replace

from fpdf.drawing_primitives import Transform

from modules.office.pdf import INK, PX, Canvas, Flow, Full, Style, chart, family, height, stack

from . import deck
from .pptx_write import number

DASH = {"dash": (3, 2), "dot": (1, 1.5)}


def _poly(points: list, w: float, h: float) -> str:
    return "M" + "L".join(f"{x * w:.2f},{y * h:.2f}" for x, y in points) + "Z"


def _regular(n: int, turn: float = -90) -> list:
    return [(math.cos(math.radians(turn + i * 360 / n)), math.sin(math.radians(turn + i * 360 / n))) for i in range(n)]


def _filled(points: list) -> list:
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return [((x - min(xs)) / (max(xs) - min(xs)), (y - min(ys)) / (max(ys) - min(ys))) for x, y in points]


def outline(kind: str, w: float, h: float) -> str:
    """Outline of a shape in a box of w × h, as `shapePath` of the editor (slides/shapes.ts)."""
    s = min(w, h)

    def head(long: float) -> list:
        k = 1 - min(0.5, s / 2 / long)
        return [(0, 0.25), (k, 0.25), (k, 0), (1, 0.5), (k, 1), (k, 0.75), (0, 0.75)]

    def oval(x, y, a, b) -> str:
        return f"M{x},{y + b}a{a},{b} 0 1,0 {2 * a},0a{a},{b} 0 1,0 {-2 * a},0Z"

    def rounded(hh, r) -> str:
        return f"M{r},0H{w - r}Q{w},0 {w},{r}V{hh - r}Q{w},{hh} {w - r},{hh}"
    if kind == "round":
        r = s * 0.16
        return f"{rounded(h, r)}H{r}Q0,{h} 0,{h - r}V{r}Q0,0 {r},0Z"
    if kind == "ellipse":
        return oval(0, 0, w / 2, h / 2)
    if kind == "ring":
        return oval(0, 0, w / 2, h / 2) + oval(s / 4, s / 4, w / 2 - s / 4, h / 2 - s / 4)
    if kind == "heart":
        c = [(0.5, 1), (0.2, 0.72), (0, 0.52), (0, 0.28), (0, 0.08), (0.14, 0), (0.26, 0), (0.38, 0), (0.47, 0.09),
             (0.5, 0.2), (0.53, 0.09), (0.62, 0), (0.74, 0), (0.86, 0), (1, 0.08), (1, 0.28), (1, 0.52), (0.8, 0.72),
             (0.5, 1)]
        p = [f"{x * w:.2f},{y * h:.2f}" for x, y in c]
        return f"M{p[0]}" + "".join(f"C{p[i]} {p[i + 1]} {p[i + 2]}" for i in range(1, 19, 3)) + "Z"
    if kind == "can":
        r = min(h / 4, s / 8)
        return (f"M0,{r}A{w / 2},{r} 0 0,1 {w},{r}V{h - r}A{w / 2},{r} 0 0,1 0,{h - r}Z"
                f"M0,{r}A{w / 2},{r} 0 0,0 {w},{r}")
    if kind == "bubble":
        hh = h * 0.82
        r = min(w, hh) * 0.16
        return f"{rounded(hh, r)}H{w * .42}L{w * .24},{h}L{w * .2},{hh}H{r}Q0,{hh} 0,{hh - r}V{r}Q0,0 {r},0Z"
    k = min(0.5, s / w * 0.25)
    half = min(1, s / w * 0.5)
    a, b = s / w * 0.25, s / h * 0.25
    right = head(w)
    both = right[1][0]
    inner = [(x * 0.382, y * 0.382) for x, y in _regular(5, -54)]
    points = {
        "triangle": [(0.5, 0), (1, 1), (0, 1)], "rtriangle": [(0, 0), (1, 1), (0, 1)],
        "diamond": [(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)], "pentagon": _filled(_regular(5)),
        "octagon": _filled(_regular(8, 22.5)),
        "hexagon": [(k, 0), (1 - k, 0), (1, 0.5), (1 - k, 1), (k, 1), (0, 0.5)],
        "parallelogram": [(a, 0), (1, 0), (1 - a, 1), (0, 1)], "trapezoid": [(a, 0), (1 - a, 0), (1, 1), (0, 1)],
        "star": _filled([p for pair in zip(_regular(5), inner, strict=True) for p in pair]),
        "cross": [(a, 0), (1 - a, 0), (1 - a, b), (1, b), (1, 1 - b), (1 - a, 1 - b), (1 - a, 1), (a, 1), (a, 1 - b),
                  (0, 1 - b), (0, b), (a, b)],
        "bolt": [(0.39, 0), (0.6, 0.28), (0.51, 0.32), (0.77, 0.56), (0.68, 0.6), (1, 1), (0.46, 0.69), (0.56, 0.64),
                 (0.23, 0.45), (0.35, 0.39), (0, 0.18)],
        "arrow": right, "arrowleft": [(1 - x, y) for x, y in right], "arrowdown": [(y, x) for x, y in head(h)],
        "arrowup": [(y, 1 - x) for x, y in head(h)],
        "arrowboth": [(1 - both, 0.25), (both, 0.25), *right[2:5], (both, 0.75), (1 - both, 0.75), (1 - both, 1),
                      (0, 0.5), (1 - both, 0)],
        "chevron": [(0, 0), (1 - half, 0), (1, 0.5), (1 - half, 1), (0, 1), (half, 0.5)],
        "tag": [(0, 0), (1 - half, 0), (1, 0.5), (1 - half, 1), (0, 1)],
    }.get(kind, [(0, 0), (1, 0), (1, 1), (0, 1)])
    return _poly(points, w, h)


class Painter:
    def __init__(self, content: dict, ctx, title: str, pages: int | None):
        self.content, self.ctx, self.theme = content, ctx, deck.theme(content)
        self.c = Canvas(title, pages)

    def color(self, value) -> str | None:
        v = deck.ink(value, self.theme)
        return f"#{v.lower()}" if v else None

    def element(self, e: dict) -> None:
        x, y, w, h = (e[k] * PX for k in "xywh")
        w, h = max(0.5, w), max(0.5, h)
        if e.get("rot"):
            with self.c.pdf.rotation(-e["rot"], x + w / 2, y + h / 2):
                self.inside(e, x, y, w, h)
        else:
            self.inside(e, x, y, w, h)

    def inside(self, e: dict, x, y, w, h) -> None:
        kind = e["type"]
        if e.get("flipX") or e.get("flipY"):
            mirror = Transform.scaling(-1 if e.get("flipX") else 1, -1 if e.get("flipY") else 1)
            with self.c.pdf.transform(mirror.about(x + w / 2, y + h / 2)):
                self.shape(e, kind, x, y, w, h)
        else:
            self.shape(e, kind, x, y, w, h)
        if e.get("doc"):
            self.words(e, x, y, w, h)

    def shape(self, e: dict, kind: str, x, y, w, h) -> None:
        alpha = 1 if e.get("alpha") is None else e["alpha"] / 100
        fill, stroke = self.color(e.get("fill")), self.color(e.get("stroke"))
        if kind == "image":
            self.picture(e, x, y, w, h, alpha)
        elif kind == "chart":
            spec = e.get("chart") or {}
            top, *rows = [[str(v) for v in r] for r in spec.get("rows") or [[]]]
            chart(self.c, (x, y, w, h), spec.get("type") or "bar", [r[0] if r else "" for r in rows],
                  [(name, [number(r[i + 1]) if len(r) > i + 1 else None for r in rows])
                   for i, name in enumerate(top[1:9])], [number(r[0]) if r else None for r in rows], size=10)
        elif kind == "shape" and e.get("shape") == "line":
            thick = e["sw"] * PX if e.get("sw") else max(2, min(e["h"], 12)) * PX
            color = stroke or fill or self.color("text")
            middle, tip, heads = y + h / 2, thick * 3, e.get("heads")
            start, end = x + (tip * 0.8 if heads == 2 else 0), x + w - (tip * 0.8 if heads else 0)
            self.c.path(f"M{start},{middle}L{end},{middle}",
                        stroke=color, width=thick, alpha=alpha, dash=self.dash(e, thick))
            for on, at, to in ((heads, x + w, 1), (heads == 2, x, -1)):
                if on:
                    self.c.path(f"M{at},{middle}L{at - to * tip},{middle - thick * 1.5}L{at - to * tip},"
                                f"{middle + thick * 1.5}Z", color, alpha=alpha)
        elif kind == "shape" or fill or stroke:
            wide = (e.get("sw") or 3) * PX if stroke else 0
            d = outline(e.get("shape") or "rect" if kind == "shape" else "rect", max(1, w - wide), max(1, h - wide))
            if e.get("shadow") and fill:
                self.placed(d, x + wide / 2 + 1, y + wide / 2 + 5, "#000000", None, 0, alpha * 0.22)
            if fill or stroke:
                self.placed(d, x + wide / 2, y + wide / 2, fill, stroke, wide, alpha, self.dash(e, wide))

    @staticmethod
    def dash(e: dict, width: float) -> tuple:
        return tuple(k * width for k in DASH[e["dash"]]) if e.get("dash") else ()

    def placed(self, d: str, x, y, fill, stroke, width, alpha, dash=()) -> None:
        with self.c.pdf.transform(Transform.translation(x, y)):
            self.c.path(d, fill, stroke, width, dash, alpha)

    def picture(self, e: dict, x, y, w, h, alpha: float) -> None:
        from PIL import Image, ImageEnhance, ImageOps
        found = self.ctx.read(e.get("src")) if self.ctx else None
        img = self.c.picture(found[0])[0] if found else None
        if img is None:
            return
        if e.get("crop"):
            left, top, right, bottom = e["crop"]
            img = img.crop((round(left * img.width), round(top * img.height),
                            max(round(left * img.width) + 1, round((1 - right) * img.width)),
                            max(round(top * img.height) + 1, round((1 - bottom) * img.height))))
        elif e.get("fit") == "cover":
            k = max(w / img.width, h / img.height)
            img = ImageOps.fit(img, (max(1, round(w / k)), max(1, round(h / k))))
        else:
            k = min(w / img.width, h / img.height)
            x, y = x + (w - img.width * k) / 2, y + (h - img.height * k) / 2
            w, h = img.width * k, img.height * k
        band = img.getchannel("A") if img.mode == "RGBA" else None
        if e.get("bright") or e.get("contrast") or e.get("gray"):
            plain = img.convert("RGB")
            plain = ImageEnhance.Brightness(plain).enhance(1 + (e.get("bright") or 0) / 100)
            plain = ImageEnhance.Contrast(plain).enhance(1 + (e.get("contrast") or 0) / 100)
            img = ImageOps.grayscale(plain).convert("RGB") if e.get("gray") else plain
        if alpha < 1:
            band = (band or Image.new("L", img.size, 255)).point(lambda v: round(v * alpha))
        if band is not None:
            img = img.convert("RGB")
            img.putalpha(band)
        pdf, mask = self.c.pdf, e.get("mask")
        if mask == "ellipse":
            with pdf.local_context(), pdf.elliptic_clip(x, y, w, h):
                self.c.image(img, x, y, w, h, str(e.get("alt") or ""))
        elif mask == "round":
            self.c.image(_rounded(img), x, y, w, h, str(e.get("alt") or ""))
        else:
            self.c.image(img, x, y, w, h, str(e.get("alt") or ""))
        if stroke := self.color(e.get("stroke")):
            wide = (e.get("sw") or 3) * PX
            self.placed(outline(mask or "rect", max(1, w - wide), max(1, h - wide)), x + wide / 2, y + wide / 2, None,
                        stroke, wide, alpha, self.dash(e, wide))

    def words(self, e: dict, x, y, w, h) -> None:
        title = e.get("role") == "title"
        s = Style(font=family(self.theme["title" if title else "body"]), size=e.get("size") or 18, bold=title,
                  color=self.color(e.get("color") or "text") or INK)
        flow, room = Flow(self.c, self.ctx, dense=True), max(20, w - 28 * PX)
        flow.table = _table(flow, (self.color("accent"), self.color("back")), self.color("back"))
        pieces = list(flow.blocks((e.get("doc") or {}).get("content"), room, s,
                                  "center" if e["type"] == "shape" else "left"))
        for i, note in enumerate(flow.notes, 1):         # a slide has no foot: the notes follow the text
            pieces += flow.paragraph([{"type": "text", "text": f"{i}. {note}"}], room, replace(s, size=s.size * 0.6))
        free = h - 20 * PX - height(pieces)
        down = {"middle": free / 2, "bottom": free}.get(e.get("valign"), 0)
        stack(pieces, x + 14 * PX, y + 10 * PX + down)

    def save(self) -> tuple[bytes, set[str]]:
        w, h = deck.W * PX, deck.H * PX
        try:
            for i, s in enumerate(self.content["slides"], 1):
                self.c.page(w, h, self.color(s.get("bg") or "back"))
                for e in sorted(s["elements"], key=lambda e: e.get("z") or 0):
                    self.element(e)
                if self.content.get("numbers"):
                    self.c.label(w - 24, h - 18, str(i), Style(size=14, color=self.color("soft") or INK), "right")
        except Full:
            pass
        return self.c.output(), self.c.lost


def _table(flow: Flow, head: tuple, back: str | None):
    draw = flow.table
    return lambda n, width, base: draw(n, width, base, head=head, back=back)


def _rounded(img):
    from PIL import Image, ImageChops, ImageDraw
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.width - 1, img.height - 1), min(img.size) * 0.16, fill=255)
    if img.mode == "RGBA":
        mask = ImageChops.multiply(mask, img.getchannel("A"))
    out = img.convert("RGB")
    out.putalpha(mask)
    return out


def dump(content: dict, ctx, title: str, pages: int | None = None) -> tuple[bytes, set[str]]:
    return Painter(content, ctx, title, pages).save()
