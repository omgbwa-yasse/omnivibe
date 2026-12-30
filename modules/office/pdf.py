"""Documents of the office → PDF/A (ISO 19005), without a browser nor an office suite on the server.

`Canvas` draws on the pages with embedded fonts, `Flow` turns the rich text of the editors into pieces of known
height, `Book` lays the pieces on pages. Notes and Word use the three; Excel and PowerPoint draw their own pages with
the first two. Positions are in points, from the top left corner of the page.
"""
from __future__ import annotations

import io
import math
import re
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path

from fpdf import FPDF
from fpdf.enums import PathPaintRule, TextMode
from fpdf.svg import svg_path_converter

from .richtext import inline_text
from .tex import BIG, Parser

MAX_PAGES = 1000
LEVEL = "PDF/A-2B"
FONTS = Path(__file__).parent / "fonts"
FILES = {"sans": "Carlito", "arial": "LiberationSans", "serif": "LiberationSerif", "mono": "LiberationMono",
         "signs": "DejaVuSans"}
MM = 72 / 25.4
PX = 0.75
INK, SOFT, LINE, LINK = "#17202e", "#5b6678", "#9aa4b5", "#1d4ed8"
SIZES = {"A4": (210, 297), "A5": (148, 210), "Letter": (216, 279)}
MARKS = {"circle": "○", "square": "■", "dash": "–", "check": "✓"}
RIGHT_TO_LEFT = re.compile(r"[\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufeff]")


class TooLong(ValueError):
    """More pages than a server should draw in one go."""


class Full(Exception):
    """The wanted number of pages is reached."""


def rgb(value) -> str | None:
    """`#rrggbb`, `#rgb` or `rgb(…)` → #rrggbb."""
    v = str(value or "").strip().lower()
    if re.fullmatch(r"#[0-9a-f]{6}", v):
        return v
    if m := re.fullmatch(r"#([0-9a-f])([0-9a-f])([0-9a-f])", v):
        return "#" + "".join(c * 2 for c in m.groups())
    if m := re.match(r"rgba?\((\d+)[ ,]+(\d+)[ ,]+(\d+)", v):
        return "#" + "".join(f"{min(255, int(c)):02x}" for c in m.groups())
    return None


def points(value) -> float | None:
    m = re.fullmatch(r"([\d.]+)(pt|px)?", str(value or "").strip())
    size = float(m[1]) * (PX if m[2] == "px" else 1) if m else 0
    return size if 1 <= size <= 400 else None


def between(value, low: float, high: float, default: float = 0) -> float:
    try:
        return min(high, max(low, float(value)))
    except (TypeError, ValueError):
        return default


def family(name) -> str:
    n = str(name or "").split(",")[0].strip("\"' ").lower()
    if re.search("arial|helvet|verdana|segoe|tahoma|trebuchet|liberation sans", n):
        return "arial"
    if re.search("courier|mono|consol", n):
        return "mono"
    return "serif" if re.search("times|georgia|cambria|garamond|palatino|^serif|liberation serif", n) else "sans"


@dataclass(frozen=True)
class Style:
    font: str = "sans"
    size: float = 11
    bold: bool = False
    italic: bool = False
    under: bool = False
    strike: bool = False
    color: str = INK
    back: str | None = None
    rise: int = 0                                        # 1 superscript, -1 subscript
    link: str = ""


# ── Pages and drawing ─────────────────────────────────────────────────────────────────────────
class Canvas:
    def __init__(self, title: str, pages: int | None = None):
        self.pdf = FPDF(unit="pt", enforce_compliance=LEVEL)
        self.pdf.set_auto_page_break(False)
        self.pdf.set_margin(0)
        self.pdf.set_title(title or "Document")
        self.pdf.set_creator("Omni")
        self.pdf.set_lang("fr")
        self.limit = pages
        self.lost: set[str] = set()                      # characters no font can draw faithfully
        self._known: dict[tuple, tuple] = {}
        self._images: dict[str, tuple] = {}

    @property
    def number(self) -> int:
        return self.pdf.page

    def page(self, w: float, h: float, color: str | None = None) -> None:
        if self.limit and self.pdf.page >= self.limit:
            raise Full
        if self.pdf.page >= MAX_PAGES:
            raise TooLong
        self.pdf.add_page(format=(w, h))
        if color and color != "#ffffff":
            self.rect(0, 0, w, h, fill=color)

    def output(self) -> bytes:
        return bytes(self.pdf.output())

    # ── text ──
    def _font(self, name: str, style: str) -> tuple:
        """(key, font, characters it draws); a font file is read and embedded only when it is used."""
        bold, italic = "B" in style, "I" in style
        if name in ("mono", "signs"):
            italic = False
        key = (name, bold, italic)
        if key not in self._known:
            end = {(False, False): "Regular", (True, False): "Bold", (False, True): "Italic",
                   (True, True): "BoldItalic"}[bold, italic]
            file = f"DejaVuSans{'-Bold' if bold else ''}.ttf" if name == "signs" else f"{FILES[name]}-{end}.ttf"
            mark = ("B" if bold else "") + ("I" if italic else "")
            self.pdf.add_font(name, mark, str(FONTS / file))
            font = self.pdf.fonts[name + mark]
            self._known[key] = (name, mark, font, {}, frozenset(font.cmap))
        return self._known[key]

    def runs(self, text: str, s: Style) -> list[tuple[tuple, str, float]]:
        """The text cut by font: what the chosen font lacks comes from the font of signs."""
        style = ("B" if s.bold else "") + ("I" if s.italic else "")
        own, out = self._font(s.font, style), []
        size = s.size * (0.65 if s.rise else 1)
        for ch in text:
            f, c = own, "\u00a0" if ch == "\t" else ch
            if ord(c) < 32 or c in "\u200b\ufeff\ufe0f":
                continue
            if ord(c) not in f[4]:
                if c in "\u2002\u2003\u2009\u202f\u2011":
                    c = "-" if c == "\u2011" else "\u00a0"
                else:
                    f = self._font("signs", style)
                    if ord(c) not in f[4] or RIGHT_TO_LEFT.match(c):
                        self.lost.add(c)
                        c = c if ord(c) in f[4] else "\u25a1"
            w = f[3].get(c)
            if w is None:
                w = f[3][c] = f[2].get_text_width(c, 1000, None)[1] / 1000
            if out and out[-1][0] is f:
                out[-1][1].append(c)
                out[-1][2] += w * size
            else:
                out.append([f, [c], w * size])
        return [(f, "".join(t), w) for f, t, w in out]

    def width(self, text: str, s: Style) -> float:
        return sum(w for _f, _t, w in self.runs(text, s))

    def text(self, x: float, base: float, text: str, s: Style) -> float:
        """Draws from x on the baseline; returns the width."""
        size = s.size * (0.65 if s.rise else 1)
        y = base - s.size * 0.36 if s.rise > 0 else base + s.size * 0.14 if s.rise else base
        runs = self.runs(text, s)
        total = sum(w for _f, _t, w in runs)
        if s.back:
            self.rect(x, base - s.size * 0.92, total, s.size * 1.2, fill=s.back)
        self.pdf.set_text_color(s.color)
        at = x
        for (name, mark, *_), t, w in runs:
            self.pdf.set_font(name, mark, size)
            self.pdf.text(at, y, t)
            at += w
        for on, dy in ((s.under, 0.12), (s.strike, -0.28)):
            if on and total:
                self.line(x, base + s.size * dy, x + total, base + s.size * dy, s.color, max(0.4, s.size / 18))
        if s.link:
            self.pdf.link(x, base - s.size * 0.9, total, s.size * 1.15, s.link)
        return total

    def cut(self, text: str, s: Style, room: float) -> str:
        """The text, shortened with « … » when it is too wide."""
        if self.width(text, s) <= room:
            return text
        while text and self.width(text + "…", s) > room:
            text = text[:-1]
        return text + "…" if text else ""

    def label(self, x: float, base: float, text: str, s: Style, align: str = "left", room: float = 0) -> None:
        text = self.cut(text, s, room) if room else text
        w = self.width(text, s)
        self.text(x - (w if align == "right" else w / 2 if align == "center" else 0), base, text, s)

    def hidden(self, x: float, base: float, text: str, w: float, size: float) -> None:
        """Text to search and copy over a picture of the page, never seen."""
        s = Style(size=max(1, size))
        text = "".join(t for _f, t, _w in self.runs(text, s))
        own = self.width(text, s)
        if not text.strip() or not own:
            return
        self.pdf.text_mode = TextMode.INVISIBLE
        self.pdf.set_stretching(between(100 * w / own, 1, 1000, 100))
        self.text(x, base, text, s)
        self.pdf.set_stretching(100)
        self.pdf.text_mode = TextMode.FILL

    # ── lines and shapes ──
    def line(self, x1, y1, x2, y2, color: str = LINE, width: float = 0.6, dash: tuple = ()) -> None:
        self.pdf.set_draw_color(color)
        self.pdf.set_line_width(width)
        if dash:
            self.pdf.set_dash_pattern(dash[0], dash[1])
        self.pdf.line(x1, y1, x2, y2)
        if dash:
            self.pdf.set_dash_pattern()

    def rect(self, x, y, w, h, fill: str | None = None, stroke: str | None = None, width: float = 0.6) -> None:
        if fill:
            self.pdf.set_fill_color(fill)
        if stroke:
            self.pdf.set_draw_color(stroke)
            self.pdf.set_line_width(width)
        if fill or stroke:
            self.pdf.rect(x, y, w, h, style=("D" if stroke else "") + ("F" if fill else ""))

    def path(self, d: str, fill: str | None = None, stroke: str | None = None, width: float = 1, dash: tuple = (),
             alpha: float = 1) -> None:
        """An SVG path in points of the page."""
        with self.pdf.new_path(paint_rule=PathPaintRule.STROKE_FILL_EVENODD if fill and stroke else
                               PathPaintRule.FILL_EVENODD if fill else PathPaintRule.STROKE) as p:
            p.style.auto_close = False
            p.style.fill_color = fill
            p.style.stroke_color = stroke
            p.style.stroke_width = width
            p.style.stroke_join_style = "round"
            p.style.fill_opacity = p.style.stroke_opacity = alpha
            p.style.stroke_dash_pattern = list(dash) or None
            svg_path_converter(p, d)

    def picture(self, data: bytes) -> tuple:
        """(picture, width, height); None when the file cannot be read."""
        from PIL import Image, ImageOps
        key = str(hash(data))
        if key not in self._images:
            try:
                img = Image.open(io.BytesIO(data))
                img.load()
                img = ImageOps.exif_transpose(img)
                img = img.convert("RGBA" if img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info else "RGB")
            except Exception:                            # noqa: BLE001 — a broken picture does not lose the document
                img = None
            self._images[key] = (img, *(img.size if img else (0, 0)))
        return self._images[key]

    def image(self, img, x, y, w, h, alt: str = "") -> None:
        self.pdf.image(img, x, y, w, h, alt_text=alt or None)


# ── Rich text ─────────────────────────────────────────────────────────────────────────────────
@dataclass
class Atom:
    """A word, a space, a line break or a drawn box (formula) of a line."""
    kind: str
    w: float = 0
    text: str = ""
    style: Style = field(default_factory=Style)
    up: float = 0                                        # above and under the baseline
    down: float = 0
    draw: Callable | None = None
    note: int = 0


@dataclass
class Piece:
    """Something that is never cut between two pages. `draw` receives the left and the top."""
    h: float
    draw: Callable[[float, float], None]
    before: float = 0
    notes: list[int] = field(default_factory=list)
    keep: bool = False                                   # stays with the next one (titles)
    new_page: bool = False


def height(pieces: list[Piece]) -> float:
    return sum(p.h + (p.before if i else 0) for i, p in enumerate(pieces))


def stack(pieces: list[Piece], x: float, y: float) -> None:
    for i, p in enumerate(pieces):
        y += p.before if i else 0
        p.draw(x, y)
        y += p.h


def roman(n: int) -> str:
    out = ""
    for v, s in ((1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"), (50, "l"), (40, "xl"),
                 (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        out, n = out + s * (n // v), n % v
    return out


def ordinal(n: int, kind: str) -> str:
    if kind in ("i", "I"):
        return roman(n) if kind == "i" else roman(n).upper()
    if kind in ("a", "A") and n > 0:
        out = ""
        while n:
            n, rest = divmod(n - 1, 26)
            out = chr(97 + rest) + out
        return out if kind == "a" else out.upper()
    return str(n)


class Flow:
    """Blocks of the editor → pieces. `room` is the tallest piece a page accepts; `dense`: text box of a slide."""

    def __init__(self, canvas: Canvas, ctx, room: float = 10_000, dense: bool = False, heads: list | None = None):
        self.c, self.ctx, self.room, self.dense = canvas, ctx, room, dense
        self.notes: list[str] = []
        self.known = heads or []                         # (level, text, page) of a first pass, for the contents
        self.heads: list[tuple[int, str, int]] = []

    # ── lines ──
    def atoms(self, nodes: Iterable[dict], base: Style) -> Iterator[Atom]:
        for n in nodes or []:
            kind, a = n.get("type"), n.get("attrs") or {}
            if kind == "hardBreak":
                yield Atom("br", style=base)
            elif kind == "chip":
                yield from self.words(str(a.get("label") or ""), self.marked(n, base))
            elif kind == "equation":
                w, up, down, draw = self.math(("row", Parser(str(a.get("tex") or "")).row("")), base)
                yield Atom("box", w, str(a.get("tex") or ""), base, up, down, draw)
            elif kind == "footnote":
                self.notes.append(str(a.get("note") or ""))
                s = replace(base, rise=1)
                t = str(len(self.notes))
                yield Atom("word", self.c.width(t, s), t, s, note=len(self.notes))
            elif kind == "text":
                yield from self.words(n.get("text", ""), self.marked(n, base))
            else:
                yield from self.atoms(n.get("content"), base)

    def marked(self, n: dict, base: Style) -> Style:
        marks = {m.get("type"): m.get("attrs") or {} for m in n.get("marks") or []}
        if not marks:
            return base
        style = marks.get("textStyle", {})
        href = str(marks.get("link", {}).get("href") or "")
        link = href if re.match(r"(https?://|mailto:)", href, re.I) else ""
        code = "code" in marks
        back = rgb(marks.get("highlight", {}).get("color") or style.get("backgroundColor")) or (
            "#fff2a8" if "highlight" in marks else "#eef1f6" if code else base.back)
        return replace(
            base, bold=base.bold or "bold" in marks, italic=base.italic or "italic" in marks,
            under="underline" in marks or bool(link), strike="strike" in marks, back=back, link=link,
            color=rgb(style.get("color")) or (LINK if link else base.color), size=points(style.get("fontSize"))
            or base.size, rise=1 if "superscript" in marks else -1 if "subscript" in marks else 0,
            font="mono" if code else family(style["fontFamily"]) if style.get("fontFamily") else base.font)

    def words(self, text: str, s: Style) -> Iterator[Atom]:
        for part in re.findall(r"\n|[^\S\n\u00a0\u202f]+|(?:[^\s]|[\u00a0\u202f])+", text):
            if part == "\n":
                yield Atom("br", style=s)
            else:
                yield Atom("word" if part.strip(" \t") else "space", self.c.width(part, s), part, s)

    def lines(self, atoms: Iterable[Atom], width: float, first: float = 0) -> Iterator[tuple[list[Atom], bool]]:
        """Lines of atoms and whether each one ends its paragraph. Words that touch are never separated."""
        line: list[Atom] = []
        used, group, gw = first, [], 0.0

        def close(end: bool):
            nonlocal line, used
            while line and line[-1].kind == "space":
                line.pop()
            done, line, used = line, [], 0.0
            return done, end
        for a in [*atoms, None]:
            if a is not None and a.kind in ("word", "box"):
                group.append(a)
                gw += a.w
                continue
            if group:
                if used + gw > width + 0.01 and any(x.kind != "space" for x in line):
                    yield close(False)
                if gw > width - used + 0.01:             # longer than a line: cut anywhere
                    for x in group:
                        for y in self.cut(x, width):
                            if used + y.w > width + 0.01 and line:
                                yield close(False)
                            line.append(y)
                            used += y.w
                else:
                    line += group
                    used += gw
                group, gw = [], 0.0
            if a is None:
                yield close(True)
            elif a.kind == "br":
                yield [*close(True)[0], a], True
            elif line or a.text.strip(" ") or len(a.text) > 1:
                line.append(a)
                used += a.w

    def cut(self, a: Atom, width: float) -> list[Atom]:
        if a.kind == "box" or a.w <= width:
            return [a]
        return [replace(a, text=ch, w=self.c.width(ch, a.style), note=a.note if i == 0 else 0)
                for i, ch in enumerate(a.text)]

    def paragraph(self, nodes, width: float, base: Style, align: str = "left", spacing: float = 1.35,
                  first: tuple | None = None) -> Iterator[Piece]:
        """One piece per line. `first`: (offset, draw(x, baseline)) for the sign of a list item."""
        for i, (line, end) in enumerate(self.lines(self.atoms(nodes, base), width)):
            real = [a for a in line if a.kind != "br"]
            size = max((a.style.size for a in line), default=base.size)
            up = max([size * 0.78, *(a.up for a in real)])
            down = max([size * 0.22, *(a.down for a in real)])
            extra = size * (spacing - 1)
            slack = max(0, width - sum(a.w for a in real))
            gaps = sum(a.kind == "space" for a in real)
            wider = slack / gaps if align == "justify" and gaps and not end else 0
            shift = slack if align == "right" else slack / 2 if align == "center" else 0

            def draw(x, y, real=real, up=up, extra=extra, wider=wider, shift=shift, sign=first if i == 0 else None):
                base_y, at = y + extra / 2 + up, x + shift
                if sign:
                    sign[1](x - sign[0], base_y)
                for a in real:
                    if a.draw:
                        a.draw(at, base_y)
                    elif a.kind == "word" or a.style.back or a.style.under or a.style.strike:
                        self.c.text(at, base_y, a.text, a.style)
                    at += a.w + (wider if a.kind == "space" else 0)
            yield Piece(up + down + extra, draw, notes=[a.note for a in real if a.note])

    # ── formulas ──
    def math(self, x: tuple, s: Style) -> tuple[float, float, float, Callable]:
        """(width, above, under the baseline, draw) of a formula."""
        c, size = self.c, s.size
        if x[0] == "t":
            letter = len(x[1]) == 1 and x[1].isalpha()
            own = replace(s, font="serif", italic=letter)
            x = ("t", "−") if x[1] == "-" else x
            pad = size * 0.22 if x[1] in "=+−<>≤≥≠≈≡±×÷→←⇒∈∉⊂∪∩" and x[1] else 0
            return (c.width(x[1], own) + 2 * pad, size * 0.75, size * 0.22,
                    lambda px, y: c.text(px + pad, y, x[1], own))
        if x[0] == "row":
            parts = [self.math(y, s) for y in x[1]]

            def row(px, y):
                for w, _u, _d, draw in parts:
                    draw(px, y)
                    px += w
            return (sum(p[0] for p in parts), max([size * 0.75, *(p[1] for p in parts)]),
                    max([size * 0.22, *(p[2] for p in parts)]), row)
        less = replace(s, size=max(4, size * 0.85))
        tiny = replace(s, size=max(4, size * 0.68))
        if x[0] == "frac":
            (w1, u1, d1, one), (w2, u2, d2, two) = (self.math(("row", p), less) for p in x[1:])
            w, axis = max(w1, w2) + size * 0.3, size * 0.27

            def frac(px, y):
                one(px + (w - w1) / 2, y - axis - d1 - size * 0.08)
                c.line(px + 1, y - axis, px + w - 1, y - axis, s.color, size / 20)
                two(px + (w - w2) / 2, y - axis + u2 + size * 0.08)
            return w, axis + u1 + d1 + size * 0.1, u2 + d2 - axis + size * 0.1, frac
        if x[0] == "sqrt":
            w, u, d, inner = self.math(("row", x[1]), s)
            deg = self.math(("row", x[2]), tiny) if x[2] else None
            left = size * 0.6 + (max(0, deg[0] - size * 0.25) if deg else 0)

            def root(px, y):
                if deg:
                    deg[3](px, y - u * 0.55)
                a, top = px + left, y - u - size * 0.1
                c.path(f"M{a - size * .55},{y - size * .2}L{a - size * .4},{y - size * .3}L{a - size * .22},{y + d}"
                       f"L{a - size * .05},{top}L{a + w + 1},{top}", stroke=s.color, width=size / 20)
                inner(a, y)
            return left + w + size * 0.15, u + size * 0.15, d, root
        _k, a, up, down = x
        big = a[0] == "t" and a[1] and a[1] in BIG
        w, u, d, main = self.math(a, replace(s, size=size * 1.5) if big else s)
        hi = self.math(("row", up), tiny) if up else None
        lo = self.math(("row", down), tiny) if down else None
        if big and a[1] != "∫":
            wide = max(w, hi[0] if hi else 0, lo[0] if lo else 0)

            def tall(px, y):
                main(px + (wide - w) / 2, y + size * 0.2)
                if hi:
                    hi[3](px + (wide - hi[0]) / 2, y - u + size * 0.1 - hi[2])
                if lo:
                    lo[3](px + (wide - lo[0]) / 2, y + d + size * 0.1 + lo[1])
            return (wide + size * 0.1, u + (hi[1] + hi[2] if hi else 0), d + size * 0.1 + (lo[1] + lo[2] if lo else 0),
                    tall)
        rise, drop = max(size * 0.38, u - size * 0.4), max(size * 0.18, d)

        def script(px, y):
            main(px, y)
            if hi:
                hi[3](px + w, y - rise)
            if lo:
                lo[3](px + w, y + drop)
        return (w + max(hi[0] if hi else 0, lo[0] if lo else 0) + size * 0.05, max(u, rise + hi[1] if hi else 0),
                max(d, drop + lo[2] if lo else 0), script)

    # ── blocks ──
    def blocks(self, nodes: Iterable[dict], width: float, base: Style, align: str = "left",
               depth: int = 0) -> Iterator[Piece]:
        for n in nodes or []:
            yield from self.block(n, width, base, align, depth)

    def block(self, n: dict, width: float, base: Style, align: str = "left", depth: int = 0) -> Iterator[Piece]:
        kind, a = n.get("type"), n.get("attrs") or {}
        if kind in ("paragraph", "heading"):
            yield from self.text_block(n, width, base, align)
        elif kind in ("bulletList", "orderedList", "taskList"):
            yield from self.list(n, width, base, align, depth)
        elif kind == "blockquote":
            soft = replace(base, color=SOFT if base.color == INK else base.color, italic=not self.dense)
            yield from self.framed(list(self.blocks(n.get("content"), width - 14, soft, align)), 14,
                                   lambda x, y, h: self.c.rect(x, y, 2.5, h, fill="#c9d2df"))
        elif kind == "codeBlock":
            mono = replace(base, font="mono", size=base.size * 0.86)
            lines = list(self.paragraph([{"type": "text", "text": "".join(inline_text(c) for c in n.get("content")
                                                                          or []).replace("\t", "    ")}],
                                        width - 16, mono, spacing=1.45))
            yield from self.framed(lines, 8, lambda x, y, h: self.c.rect(x, y, width, h + 0.3, fill="#eef1f6"))
        elif kind == "image":
            yield self.image(a, width)
        elif kind == "table":
            yield from self.table(n, width, base)
        elif kind == "toc":
            yield from self.contents(width, base)
        elif kind == "pageBreak":
            yield Piece(0, lambda x, y: None, new_page=True)
        elif kind == "horizontalRule":
            yield Piece(12, lambda x, y: self.c.line(x, y + 6, x + width, y + 6), before=4)
        else:
            yield from self.blocks(n.get("content"), width, base, align, depth)

    @staticmethod
    def framed(pieces: list[Piece], left: float, deco: Callable) -> Iterator[Piece]:
        for i, p in enumerate(pieces):
            gap = p.before if i else 0

            def draw(x, y, p=p, gap=gap):
                deco(x, y, p.h + gap)
                p.draw(x + left, y + gap)
            yield replace(p, h=p.h + gap, draw=draw, before=0 if i else max(p.before, 6))

    def text_block(self, n: dict, width: float, base: Style, align: str, first: tuple | None = None) -> Iterator[Piece]:
        a, size = n.get("attrs") or {}, base.size
        head = min(4, int(a.get("level") or 1)) if n.get("type") == "heading" else 0
        spacing, gap, keep = 1.2 if self.dense else 1.4, size * (0.4 if self.dense else 0.6), bool(head)
        if head and self.dense:
            base = replace(base, bold=True)
        elif head:
            base = replace(base, bold=True, size=size * (1.75, 1.35, 1.12, 1)[head - 1])
            spacing, gap = 1.25, size * (1.5 if head < 3 else 1.1)
        elif a.get("look") == "title":
            base, spacing = replace(base, bold=True, size=size * 2.3), 1.2
        elif a.get("look") == "subtitle":
            base = replace(base, size=size * 1.35, color=SOFT)
        for c in n.get("content") or []:
            for m in c.get("marks") or []:
                if m.get("type") == "textStyle" and (own := (m.get("attrs") or {}).get("lineHeight")):
                    spacing = between(own, 0.5, 5, spacing)
        indent = between(a.get("indent"), 0, 12) * (2.5 * size if self.dense else 10 * MM)
        if a.get("before") is not None:
            gap = between(a["before"], 0, 72, gap)
        extra = between(a.get("after"), 0, 72)
        lines = list(self.paragraph(n.get("content"), max(20, width - indent), base, a.get("textAlign") or align,
                                    spacing, first))
        label = inline_text(n).strip()
        for i, p in enumerate(lines):
            def draw(x, y, p=p, mark=head and i == 0):
                if mark and label and not self.dense:
                    self.heads.append((head, label, self.c.number))
                p.draw(x + indent, y)
            yield replace(p, draw=draw, before=0 if i else gap, keep=keep,
                          h=p.h + (extra if i == len(lines) - 1 else 0))

    def list(self, n: dict, width: float, base: Style, align: str, depth: int) -> Iterator[Piece]:
        a, kind = n.get("attrs") or {}, n.get("type")
        left = base.size * (1.2 if self.dense else 1.75)
        start = int(between(a.get("start"), 0, 9999, 1))
        for i, item in enumerate(n.get("content") or []):
            done = bool((item.get("attrs") or {}).get("checked"))
            if kind == "orderedList":
                sign = f"{ordinal(start + i, str(a.get('type') or '1'))}."
            elif kind == "taskList":
                sign = "☑" if done else "☐"
            else:
                sign = MARKS.get(str(a.get("sign") or ""), "•○■"[min(depth, 2)])

            def bullet(x, y, sign=sign):
                s = replace(base, bold=False, size=base.size * (0.6 if sign in "○■" else 1))
                w = self.c.width(sign, s)
                at = left - w - base.size * 0.35 if kind == "orderedList" else base.size * 0.25
                self.c.text(x + at, y, sign, s)
            own = replace(base, strike=True, color=SOFT) if done and not self.dense else base
            for j, child in enumerate(item.get("content") or []):
                text = child.get("type") in ("paragraph", "heading")
                pieces = (self.text_block(child, width - left, own, align, (left, bullet)) if text and j == 0
                          else self.block(child, width - left, own, align, depth + 1))
                for k, p in enumerate(pieces):
                    near = k == 0 and not self.dense and (i or depth or j)
                    yield replace(p, before=base.size * 0.2 if near else p.before,
                                  draw=lambda x, y, p=p: p.draw(x + left, y))

    def image(self, a: dict, width: float) -> Piece:
        found = self.ctx.read(str(a.get("src") or "")) if self.ctx else None
        img, w, h = self.c.picture(found[0]) if found else (None, 0, 0)
        if img is None:
            s = Style(color=SOFT, italic=True)
            return Piece(16, lambda x, y: self.c.text(x, y + 12, f"[{a.get('alt') or 'image'}]", s), before=6)
        wide = min(width, between(a.get("width"), 0, 10_000) * PX or w * PX)
        tall = h * wide / w
        if tall > self.room - 12:
            wide, tall = wide * (self.room - 12) / tall, self.room - 12
        left = {"center": (width - wide) / 2, "right": width - wide}.get(a.get("align") or a.get("textAlign"), 0)
        return Piece(tall, lambda x, y: self.c.image(img, x + left, y, wide, tall, str(a.get("alt") or "")), before=6)

    def contents(self, width: float, base: Style) -> Iterator[Piece]:
        for i, (level, label, page) in enumerate(self.known):
            left = 12 * (level - 1)

            def draw(x, y, left=left, label=label, page=str(page)):
                w = self.c.width(page, base)
                text = self.c.cut(label, base, width - left - w - 14)
                end = x + left + self.c.width(text, base) + 4
                self.c.text(x + left, y + base.size, text, base)
                self.c.line(end, y + base.size, x + width - w - 4, y + base.size, "#c9d2df", 0.6, (1, 2))
                self.c.text(x + width - w, y + base.size, page, base)
            yield Piece(base.size * 1.5, draw, before=8 if i == 0 else 0)

    # ── tables ──
    def table(self, n: dict, width: float, base: Style, head: tuple[str, str] = ("#e8edf4", INK),
              line: str = "#c2cad6", back: str | None = None) -> Iterator[Piece]:
        rows = [r.get("content") or [] for r in n.get("content") or []]
        taken: set[tuple[int, int]] = set()
        cells = []                                       # (row, column, rows, columns, cell)
        wide: dict[int, float] = {}
        for r, row in enumerate(rows):
            c = 0
            for cell in row:
                while (r, c) in taken:
                    c += 1
                a = cell.get("attrs") or {}
                cs = int(between(a.get("colspan"), 1, 100, 1))
                rs = min(int(between(a.get("rowspan"), 1, 1000, 1)), len(rows) - r)
                taken |= {(r + y, c + x) for y in range(rs) for x in range(cs)}
                for k, w in enumerate((a.get("colwidth") or [])[:cs]):
                    if w:
                        wide[c + k] = between(w, 10, 4000)
                cells.append((r, c, rs, cs, cell))
                c += cs
        if not cells:
            return
        n_cols = max(c for _r, c in taken) + 1
        usual = sum(wide.values()) / len(wide) if wide else 1
        total = sum(wide.get(c, usual) for c in range(n_cols))
        cols = [width * wide.get(c, usual) / total for c in range(n_cols)]
        left = [sum(cols[:c]) for c in range(n_cols + 1)]
        pad = 4 if base.size < 16 else 7
        body = []
        for r, c, rs, cs, cell in cells:
            title = cell.get("type") == "tableHeader"
            s = replace(base, bold=base.bold or title, color=head[1] if title else base.color)
            fill = rgb((cell.get("attrs") or {}).get("bg")) or (head[0] if title else back)
            body.append((r, c, rs, cs, fill, list(self.blocks(cell.get("content"),
                                                              max(12, left[c + cs] - left[c] - 2 * pad), s))))
        tall = [base.size * 1.35 + 2 * pad] * len(rows)
        for r, _c, rs, _cs, _f, pieces in sorted(body, key=lambda x: x[2]):
            tall[r + rs - 1] += max(0, height(pieces) + 2 * pad - sum(tall[r:r + rs]))
        r = 0
        while r < len(rows):                             # rows joined by a merged cell stay together
            last, k = r, r
            while k <= last:
                last = max([last, *(x[0] + x[2] - 1 for x in body if x[0] == k)])
                k += 1
            h = sum(tall[r:last + 1])
            here = [x for x in body if r <= x[0] <= last]
            if h <= self.room:
                def draw(x, y, here=here, r=r):
                    for r1, c, rs, cs, fill, pieces in here:
                        top = y + sum(tall[r:r1])
                        self.c.rect(x + left[c], top, left[c + cs] - left[c], sum(tall[r1:r1 + rs]), fill, line)
                        stack(pieces, x + left[c] + pad, top + pad)
                yield Piece(h, draw, before=8 if r == 0 else 0, notes=[i for x in here for p in x[5] for i in p.notes])
            else:                                        # taller than a page: each cell continues on the next one
                yield from self.long_rows(here, left, pad, line)
            r = last + 1

    def long_rows(self, cells: list, left: list[float], pad: float, line: str) -> Iterator[Piece]:
        for r in sorted({x[0] for x in cells}):
            parts = []
            for _r, c, _rs, cs, fill, pieces in (x for x in cells if x[0] == r):
                chunks: list[list[Piece]] = [[]]
                for p in pieces:
                    if chunks[-1] and height([*chunks[-1], p]) > self.room - 2 * pad:
                        chunks.append([])
                    chunks[-1].append(p)
                parts.append((c, cs, fill, chunks))
            for i in range(max(len(x[3]) for x in parts)):
                h = max(height(x[3][i]) if i < len(x[3]) else 0 for x in parts) + 2 * pad

                def draw(x, y, parts=parts, i=i, h=h):
                    for c, cs, fill, chunks in parts:
                        self.c.rect(x + left[c], y, left[c + cs] - left[c], h, fill, line)
                        if i < len(chunks):
                            stack(chunks[i], x + left[c] + pad, y + pad)
                yield Piece(h, draw)


# ── Pages of text ─────────────────────────────────────────────────────────────────────────────
class Book:
    """Lays pieces on pages: margins, columns, header, footer, page numbers, watermark, footnotes."""

    def __init__(self, canvas: Canvas, page: dict):
        self.c, self.spec = canvas, page
        w, h = (x * MM for x in SIZES.get(page.get("size"), SIZES["A4"]))
        self.w, self.h = (h, w) if page.get("orientation") == "landscape" else (w, h)
        self.margin = between(page.get("margin") or 25, 5, 60, 25) * MM
        self.cols = int(between(page.get("columns"), 1, 3, 1))
        self.gap = 25
        self.width = (self.w - 2 * self.margin - self.gap * (self.cols - 1)) / self.cols
        self.room = self.h - 2 * self.margin
        self.flow: Flow | None = None

    def start(self) -> None:
        c, spec = self.c, self.spec
        c.page(self.w, self.h, rgb(spec.get("color")))
        if mark := str(spec.get("watermark") or "")[:40]:
            size = min(120, self.w * 1.05 / max(1, c.width(mark, Style(font="arial", size=1, bold=True))))
            s = Style(font="arial", size=size, bold=True, color="#e3e7ed")
            with c.pdf.rotation(45, self.w / 2, self.h / 2):
                c.label(self.w / 2, self.h / 2 + size * 0.35, mark, s, "center")
        s = Style(size=9, color=SOFT)
        for part, y in (("header", self.margin / 2 + 3), ("footer", self.h - self.margin / 2 + 3)):
            text = str(spec.get(part) or "")
            if spec.get("numbers") == part:
                text = f"{text}  {c.number}".strip()
            c.label(self.w / 2, y, text, s, "center", self.w - 2 * self.margin)
        self.y, self.col, self.foot, self.fresh = self.margin, 0, [], True

    def notes_height(self, notes: list) -> float:
        return sum(height(n) for n in notes) + 10 if notes else 0

    def close(self) -> None:
        if self.foot:
            y = self.h - self.margin - self.notes_height(self.foot) + 6
            self.c.line(self.margin, y, self.margin + 120, y, LINE, 0.5)
            for n in self.foot:
                stack(n, self.margin + 12, y + 4)
                y += height(n)

    def next(self) -> None:
        if self.col + 1 < self.cols:
            self.col, self.y, self.fresh = self.col + 1, self.margin, True
        else:
            self.close()
            self.start()

    def lay(self, pieces: Iterable[Piece]) -> None:
        self.start()
        group: list[Piece] = []                          # a title waits for the line that follows it
        for p in pieces:
            group.append(p)
            if p.keep and len(group) < 8:
                continue
            self.put(group)
            group = []
        self.put(group)
        self.close()

    def put(self, group: list[Piece]) -> None:
        for i, p in enumerate(group):
            if p.new_page:
                self.close()
                self.start()
                continue
            notes = [self.note(k) for k in p.notes]
            need = height(group[i:]) if i == 0 else p.h
            gap = 0 if self.fresh else p.before
            free = self.h - self.margin - self.notes_height([*self.foot, *notes])
            if self.y + gap + min(need, self.room) > free + 0.5 and not self.fresh:
                self.next()
                gap = 0
            p.draw(self.margin + self.col * (self.width + self.gap), self.y + gap)
            self.foot += notes
            self.y += gap + p.h
            self.fresh = False

    def note(self, k: int) -> list[Piece]:
        s = Style(size=8.5)
        sign = (12, lambda x, y: self.c.text(x, y, str(k), replace(s, rise=1)))
        return list(self.flow.paragraph([{"type": "text", "text": self.flow.notes[k - 1]}],
                                        self.w - 2 * self.margin - 12, s, spacing=1.25, first=sign))


def dump(content: dict, ctx, title: str, pages: int | None = None, heading: bool = False) -> tuple[bytes, set[str]]:
    """Rich text of Notes and Word → (PDF/A, characters that could not be drawn)."""
    nodes = content.get("content") or []
    has_contents = any(n.get("type") == "toc" for n in nodes)
    heads = [(min(4, int((n.get("attrs") or {}).get("level") or 1)), inline_text(n).strip(), 0)
             for n in nodes if n.get("type") == "heading" and inline_text(n).strip()]
    if heading and title:
        nodes = [{"type": "paragraph", "attrs": {"look": "title"},
                  "content": [{"type": "text", "text": title}]}, *nodes]
    for last in ((False, True) if has_contents else (True,)):   # the contents need the page of each title
        canvas = Canvas(title, pages if last else None)
        book = Book(canvas, content.get("page") or {})
        flow = book.flow = Flow(canvas, ctx, book.room, heads=heads)
        try:
            book.lay(flow.blocks(nodes, book.width, Style()))
        except Full:
            pass
        heads = flow.heads if not last else heads
    return canvas.output(), canvas.lost


# ── Charts ────────────────────────────────────────────────────────────────────────────────────
SERIES = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")


def ticks(low: float, high: float) -> list[float]:
    raw = ((high - low) or 1) / 4
    p = 10 ** math.floor(math.log10(raw))
    step = next(k * p for k in (1, 2, 2.5, 5, 10) if k * p >= raw * 0.9999)
    out, v = [], math.floor(low / step) * step
    while v < high + step * 0.999:
        out.append(float(f"{v:.12g}"))
        v += step
    return out


def short(v: float) -> str:
    for n, unit in ((1e9, " Md"), (1e6, " M"), (1e3, " k")):
        if abs(v) >= n * 10 or (abs(v) >= n and n > 1e3):
            return f"{v / n:.3g}{unit}".replace(".", ",")
    return f"{v:.6g}".replace(".", ",")


def chart(c: Canvas, box: tuple, kind: str, labels: list[str], series: list[tuple[str, list]], xs: list | None = None,
          title: str = "", size: float = 9) -> None:
    """Same types, colours and order as the charts of the editors (sheet/chart.tsx). Always on a white background."""
    x, y, w, h = box
    ink, soft = Style(size=size), Style(size=size, color=SOFT)
    c.rect(x, y, w, h, fill="#ffffff")
    if title:
        c.label(x + w / 2, y + size * 1.7, title, replace(ink, bold=True, size=size * 1.2), "center", w - 10)
        y, h = y + size * 2.2, h - size * 2.2
    series = [s for s in series if any(v is not None for v in s[1])][:8]
    if not series or w < 40 or h < 40:
        return
    if kind in ("pie", "donut"):
        parts = [(la, max(0, v or 0)) for la, v in zip(labels, series[0][1], strict=False) if (v or 0) > 0]
        if len(parts) > 8:
            kept = {id(p) for p in sorted(parts, key=lambda p: -p[1])[:7]}
            parts = [p for p in parts if id(p) in kept] + [("Autres", sum(p[1] for p in parts if id(p) not in kept))]
        total = sum(v for _l, v in parts) or 1
        radius, cx, cy, at = min(w * 0.26, h / 2 - size * 2.6), x + w / 2, y + h / 2, 0.0
        if radius < 5:
            return

        def pt(t, r):
            return f"{cx + r * math.sin(t * math.tau):.2f},{cy - r * math.cos(t * math.tau):.2f}"
        for i, (label, v) in enumerate(parts):
            end, hole = at + v / total, radius * 0.55 if kind == "donut" else 0
            stop = min(end, at + 0.9999)
            wide = 1 if end - at > 0.5 else 0
            d = f"M{pt(at, radius)}A{radius},{radius} 0 {wide},1 {pt(stop, radius)}"
            d += f"L{pt(stop, hole)}A{hole},{hole} 0 {wide},0 {pt(at, hole)}Z" if hole else f"L{cx},{cy}Z"
            c.path(d, SERIES[i], "#ffffff", 1)
            middle = (at + end) / 2
            tx, ty = (float(k) for k in pt(middle, radius + size * 0.9).split(","))
            c.label(tx, ty + size * 0.35, f"{label} : {short(v)}", ink,
                    "left" if middle < 0.5 else "right", w / 2 - abs(tx - cx) - 4)
            at = end
        return
    if len(series) > 1:                                  # names at the bottom
        room = (w - 10) / len(series)
        widths = [min(room, c.width(n, ink) + size * 2.4) for n, _v in series]
        at = x + (w - sum(widths)) / 2
        for i, (name, _v) in enumerate(series):
            c.rect(at, y + h - size * 1.45, size * 0.8, size * 0.8, fill=SERIES[i])
            c.label(at + size * 1.1, y + h - size * 0.75, name, ink, room=widths[i] - size * 1.4)
            at += widths[i]
        h -= size * 1.8
    count = max(len(v) for _n, v in series)
    values = [[(v[i] if i < len(v) else None) for i in range(count)] for _n, v in series]
    flat = [v for s in values for v in s if v is not None]
    low, high = min(flat), max(flat)
    if kind == "stack":
        high = max([0, *(sum(max(0, s[i] or 0) for s in values) for i in range(count))])
        low = min([0, *(sum(min(0, s[i] or 0) for s in values) for i in range(count))])
    if kind != "scatter" and kind != "line":
        low, high = min(0, low), max(0, high)
    marks = ticks(low, high)
    low, high = marks[0], marks[-1]
    flat_bars = kind == "hbar"
    names = [str(la) for la in labels] + [""] * (count - len(labels))
    if flat_bars:
        left = min(w * 0.35, max(c.width(n, soft) for n in names) + 8)
        bottom = size * 1.8
    else:
        left, bottom = max(c.width(short(t), soft) for t in marks) + 10, size * 1.9
    px, py, pw, ph = x + left, y + size, w - left - size * 1.5, h - bottom - size * 1.4

    def scale(v):
        k = (v - low) / ((high - low) or 1)
        return px + k * pw if flat_bars else py + ph - k * ph
    for t in marks:
        p, color = scale(t), LINE if t == 0 else "#e3e8ef"
        if flat_bars:
            c.line(p, py, p, py + ph, color, 0.5)
            c.label(p, py + ph + size * 1.2, short(t), soft, "center")
        else:
            c.line(px, p, px + pw, p, color, 0.5)
            c.label(px - 4, p + size * 0.35, short(t), soft, "right")
    if kind == "scatter":
        across = [v for v in (xs or []) if v is not None]
        if not across:
            return
        steps = ticks(min(across), max(across))
        for t in steps:
            c.label(px + (t - steps[0]) / (steps[-1] - steps[0]) * pw, py + ph + size * 1.3, short(t), soft, "center")
        for i, s in enumerate(values):
            for a, v in zip(xs, s, strict=False):
                if a is not None and v is not None:
                    dot(c, px + (a - steps[0]) / (steps[-1] - steps[0]) * pw, scale(v), size * 0.35, SERIES[i])
        return
    slot = (ph if flat_bars else pw) / count
    every = max(1, math.ceil(size * 1.3 / slot)) if flat_bars else max(1, math.ceil(max(
        min(60, c.width(n, soft)) for n in names) / slot * 0.9))
    for i, n in enumerate(names):
        if i % every:
            continue
        if flat_bars:
            c.label(px - 5, py + (i + 0.5) * slot + size * 0.35, n, soft, "right", left - 6)
        else:
            c.label(px + (i + 0.5) * slot, py + ph + size * 1.3, n, soft, "center", slot * every + 6)
    if kind in ("line", "area"):
        for i, s in enumerate(values):
            line: list[tuple[float, float]] = []
            for k, v in enumerate([*s, None]):
                if v is not None:
                    line.append((px + (k + 0.5) * slot, scale(v)))
                    continue
                if len(line) > 1:
                    d = "M" + "L".join(f"{a:.2f},{b:.2f}" for a, b in line)
                    if kind == "area":
                        c.path(f"{d}L{line[-1][0]:.2f},{scale(0):.2f}L{line[0][0]:.2f},{scale(0):.2f}Z", SERIES[i],
                               alpha=0.3)
                    c.path(d, stroke=SERIES[i], width=1.6)
                for a, b in line if count <= 40 else []:
                    dot(c, a, b, 2, SERIES[i])
                line = []
        return
    bars = 1 if kind == "stack" else len(values)
    thick = min(slot * 0.72 / bars, 34)
    for k in range(count):
        up = down = 0.0
        for i, s in enumerate(values):
            v = s[k]
            if v is None:
                continue
            start = 0.0
            if kind == "stack":
                start = up if v >= 0 else down
                up, down = (up + v, down) if v >= 0 else (up, down + v)
            a, b = sorted((scale(start), scale(start + v)))
            off = (k + 0.5) * slot + ((0 if kind == "stack" else i) - bars / 2) * thick
            gap = 0.6 if bars > 1 else 0
            if flat_bars:
                c.rect(a, py + off + gap / 2, b - a, thick - gap, fill=SERIES[i])
            else:
                c.rect(px + off + gap / 2, a, thick - gap, b - a, fill=SERIES[i])


def dot(c: Canvas, x: float, y: float, r: float, color: str) -> None:
    c.pdf.set_fill_color(color)
    c.pdf.circle(x, y, r, style="F")
