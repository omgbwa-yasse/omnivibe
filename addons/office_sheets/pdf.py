"""Spreadsheet → PDF/A: every visible sheet, its formats, colours, borders and charts (modules/office/pdf.py).

The width is reduced to fit the page, down to 60 %; beyond that the columns go on the following pages. Frozen rows are
repeated. Rules written as formulas are not computed here: the cells keep their own colours."""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import replace
from decimal import ROUND_HALF_UP, Decimal
from functools import cached_property

from modules.office.pdf import LINK, PX, SOFT, Canvas, Flow, Full, Style, between, chart, family

from .book import EPOCH, col_index, corners, grid, is_date, text_of
from .rules import dark, mixed

ROW, COL = 24, 100                                       # pixels, as in the editor
A4 = (595.28, 841.89)
MARGIN = 36
MONTHS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
SHORT = "janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.".split()
DAYS = "lundi mardi mercredi jeudi vendredi samedi dimanche".split()
LITERAL = re.compile(r'"([^"]*)"|\\(.)|_.|\*.')


# ── Displayed values, as `formatValue` of the editor (sheet/format.ts), in French ─────────────
def shown(cell: dict) -> str:
    v, fmt = cell.get("v"), (cell.get("s") or {}).get("fmt")
    if v is None or isinstance(v, (bool, str)) or not fmt or fmt in ("General", "@"):
        return text_of(cell)
    if is_date(fmt):
        return _date(v, fmt)
    sections = re.split(r';(?=(?:[^"]*"[^"]*")*[^"]*$)', fmt)
    code, n = sections[0], float(v)
    if v < 0 and len(sections) > 1 and sections[1]:
        code, n = sections[1], -n
    elif v == 0 and len(sections) > 2 and sections[2]:
        code = sections[2]
    bare = re.sub(r'"[^"]*"|\[[^\]]*\]', lambda m: "\x01" * len(m[0]), code)
    m = re.search(r"[0#?][0#?., ]*", bare)
    if not m:
        return _literal(code)
    digits = m[0].rstrip()
    after = code[m.start() + len(digits):]
    digits = re.sub(r"[ ,]+$", "", digits)
    whole, _, part = digits.partition(".")
    if "%" in code:
        n *= 100
    least, most = part.count("0"), len(re.sub(r"[^0#?]", "", part))
    text = f"{abs(n):.0f}"
    if abs(n) < 1e20:
        text = str(abs(Decimal(repr(n))).quantize(Decimal(1).scaleb(-most), ROUND_HALF_UP))
    left, _, right = text.partition(".")
    while len(right) > least and right.endswith("0"):
        right = right[:-1]
    left = left.rjust(max(1, whole.count("0")), "0")
    if "," in whole or " " in whole:
        left = re.sub(r"(?<=\d)(?=(\d{3})+$)", "\u202f", left)
    zero = not float(text)
    return (("-" if n < 0 and not zero else "") + _literal(code[:m.start()]) + left + ("," + right if right else "")
            + _literal(after))


def _literal(part: str) -> str:
    part = re.sub(r"\[\$([^\]-]*)[^\]]*\]", r"\1", part)
    return LITERAL.sub(lambda m: m[1] or m[2] or "", re.sub(r"\[[^\]]*\]", "", part))


def _date(v: float, fmt: str) -> str:
    try:
        d = EPOCH + dt.timedelta(seconds=round(v * 86400))
    except OverflowError:
        return f"{v}"
    after_hour, pm = False, bool(re.search("am/pm", fmt, re.I))

    def one(m) -> str:
        nonlocal after_hour
        t = m[0]
        if t[0] in '"\\':
            return m[1] or m[2] or ""
        k = t.lower()
        if k == "am/pm":
            return "AM" if d.hour < 12 else "PM"
        if k[0] == "[":
            return ""
        n = len(k)
        if k[0] == "y":
            return str(d.year) if n > 2 else f"{d.year % 100:02d}"
        if k[0] == "d":
            return DAYS[d.weekday()] if n > 3 else DAYS[d.weekday()][:3] + "." if n == 3 else (
                f"{d.day:02d}" if n == 2 else str(d.day))
        if k[0] == "h":
            after_hour = True
            h = d.hour % 12 or 12 if pm else d.hour
            return f"{h:02d}" if n > 1 else str(h)
        if k[0] == "s":
            return f"{d.second:02d}"
        if after_hour:
            after_hour = False
            return f"{d.minute:02d}"
        return MONTHS[d.month - 1] if n > 3 else SHORT[d.month - 1] if n == 3 else (
            f"{d.month:02d}" if n == 2 else str(d.month))
    return re.sub(r'"([^"]*)"|\\(.)|\[[^\]]*\]|am/pm|y+|m+|d+|h+|s+', one, fmt.split(";")[0], flags=re.I)


# ── Conditional formats, as `look` of the editor (sheet/rules.ts) ─────────────────────────────
def _number(raw) -> float | None:
    try:
        return float(re.sub(r"[\s\u00a0\u202f]", "", str(raw or "")).replace(",", "."))
    except ValueError:
        return None


class Look:
    def __init__(self, sheet: dict, cells: dict):
        self.cells = cells
        self.cf = [(corners(x["range"]), x) for x in sheet.get("cf") or []]
        self.bands = [(corners(x["range"]), x) for x in sheet.get("bands") or []]
        self.checks = [corners(x["range"]) for x in sheet.get("dv") or [] if x.get("kind") == "check"]
        self.facts: dict[tuple, tuple[list, dict]] = {}

    @cached_property
    def zones(self) -> list[tuple]:
        return [z for z, _x in [*self.cf, *self.bands]]

    def style(self, r: int, c: int, cell: dict) -> dict:
        own = cell.get("s") or {}
        out = own
        for z, x in self.bands:
            if z[0] <= r <= z[2] and z[1] <= c <= z[3]:
                n, head = r - z[0], x.get("head") is not False
                if head and n == 0:
                    out = {"bg": x["color"], "color": "#ffffff" if dark(x["color"]) else "#17202e", "b": True, **own}
                elif (n - head) % 2:
                    out = {"bg": mixed(x["color"], 0.86), **own}
                break
        for z, x in self.cf:
            if not (z[0] <= r <= z[2] and z[1] <= c <= z[3]):
                continue
            if x["kind"] == "scale":
                numbers = self.fact(z)[0]
                v = cell.get("v")
                if isinstance(v, (int, float)) and not isinstance(v, bool) and numbers:
                    span = numbers[-1] - numbers[0]
                    bg = _between(x.get("a") or "#ffffff", x.get("b") or "#57bb8a",
                                  (v - numbers[0]) / span if span else 1)
                    return {**out, "bg": bg, "color": "#ffffff" if dark(bg) else "#17202e"}
            elif self.matches(x, z, cell):
                return {**out, **{k: x[k] for k in ("bg", "color") if x.get(k)},
                        **({"b": True} if x.get("bold") else {})}
        return out

    def fact(self, z: tuple) -> tuple[list, dict]:
        if z not in self.facts:
            values = [x.get("v") for r, row in self.cells.items() if z[0] <= r <= z[2]
                      for c, x in row.items() if z[1] <= c <= z[3]]
            numbers = sorted(v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool))
            counts: dict[str, int] = {}
            for v in values:
                if v is not None:
                    counts[str(v).lower()] = counts.get(str(v).lower(), 0) + 1
            self.facts[z] = (numbers, counts)
        return self.facts[z]

    def matches(self, x: dict, z: tuple, cell: dict) -> bool:
        v, kind = cell.get("v"), x["kind"]
        blank = v is None or v == ""
        if kind in ("empty", "filled"):
            return blank == (kind == "empty")
        if blank or kind == "formula":
            return False
        low, text = str(v).lower(), str(x.get("a") or "").lower()
        if kind in ("text", "notext", "starts", "ends"):
            return {"text": bool(text) and text in low, "notext": text not in low,
                    "starts": bool(text) and low.startswith(text), "ends": bool(text) and low.endswith(text)}[kind]
        if kind in ("dup", "unique"):
            n = self.fact(z)[1].get(low, 0)
            return n > 1 if kind == "dup" else n == 1
        real = isinstance(v, (int, float)) and not isinstance(v, bool)
        if kind in ("top", "bottom"):
            numbers = self.fact(z)[0]
            n = int(between(_number(x.get("a")) or 10, 1, len(numbers) or 1))
            return real and (v >= numbers[-n] if kind == "top" else v <= numbers[n - 1])
        if kind in ("today", "before", "after"):
            if not real or not is_date((cell.get("s") or {}).get("fmt")):
                return False
            day, now = int(v), (dt.date.today() - EPOCH.date()).days
            return {"today": day == now, "before": day < now, "after": day > now}[kind]
        a, b = (_number(x.get(k)) if _number(x.get(k)) is not None else str(x.get(k) or "") for k in "ab")
        if str(a).startswith("=") or str(b).startswith("="):
            return False
        value = float(v) if real else low
        a, b = (k if isinstance(k, float) else k.lower() for k in (a, b))
        if type(a) is not type(value):
            return kind == "ne"
        if kind == "between":
            return type(b) is type(value) and a <= value <= b
        return {"gt": value > a, "lt": value < a, "ge": value >= a, "le": value <= a, "eq": value == a,
                "ne": value != a}.get(kind, False)


def _between(a: str, b: str, t: float) -> str:
    pairs = ((int(a[i:i + 2], 16), int(b[i:i + 2], 16)) for i in (1, 3, 5))
    return "#" + "".join(f"{round(p + (q - p) * t):02x}" for p, q in pairs)


# ── Pages ─────────────────────────────────────────────────────────────────────────────────────
class Painter:
    def __init__(self, c: Canvas, sheet: dict, name: str):
        self.c, self.sheet, self.name = c, sheet, name
        self.cells = grid(sheet)
        self.look = Look(sheet, self.cells)
        hide, widths, heights = sheet.get("hide") or {}, sheet.get("widths") or {}, sheet.get("heights") or {}
        cols, rows = {col_index(x) for x in hide.get("cols") or []}, {r - 1 for r in hide.get("rows") or []}
        for g in sheet.get("groups") or []:
            if g.get("closed"):
                r1, c1, r2, c2 = corners(g["range"])
                (rows if g.get("axis") == "r" else cols).update(
                    range(r1, r2 + 1) if g.get("axis") == "r" else range(c1, c2 + 1))
        rows |= self.filtered()
        used = [(r, k) for r, row in self.cells.items() for k, x in row.items()
                if x.get("v") not in (None, "") or any((x.get("s") or {}).get(s) for s in ("bg", "border"))]
        used += [(r2, c2) for r1, c1, r2, c2 in map(corners, sheet.get("merges") or [])
                 if self.cells.get(r1, {}).get(c1)]
        self.rows = max((r for r, _k in used), default=-1) + 1
        self.cols = max((k for _r, k in used), default=-1) + 1
        self.wide = [0 if k in cols else self.size(widths, k, True) for k in range(self.cols)]
        self.tall = [0 if r in rows else self.size(heights, r, False) for r in range(self.rows)]
        self.spread()
        self.merged: dict[tuple[int, int], tuple] = {}
        for m in sheet.get("merges") or []:
            z = corners(m)
            for r in range(z[0], min(z[2], self.rows - 1) + 1):
                for k in range(z[1], min(z[3], self.cols - 1) + 1):
                    self.merged[r, k] = z

    @staticmethod
    def size(sizes: dict, i: int, col: bool) -> float:
        from .book import col_name
        return between(sizes.get(col_name(i) if col else str(i + 1)), 2, 2000, COL if col else ROW) * PX

    def spread(self) -> None:
        """Empty columns added on the right for the texts that run over the last one."""
        more = 0.0
        for row in self.cells.values():
            if not (filled := [c for c, x in row.items() if x.get("v") not in (None, "") and c < self.cols]):
                continue
            c, s = max(filled), row[max(filled)].get("s") or {}
            if isinstance(v := row[c]["v"], str) and "\n" not in v and not s.get("wrap") and self.wide[c]:
                style = Style(font=family(s.get("font")), size=between(s.get("size"), 5, 100, 10),
                              bold=bool(s.get("b")))
                more = max(more, self.c.width(v[:400], style) + 8 - sum(self.wide[c:]))
        while more > 0:
            self.wide.append(COL * PX)
            self.cols += 1
            more -= COL * PX

    def filtered(self) -> set[int]:
        f = self.sheet.get("filter") or {}
        rules = [(col_index(k), set(v)) for k, v in (f.get("hidden") or {}).items() if v]
        if not rules:
            return set()
        out, r = set(), f["row"]
        while any(x.get("v") not in (None, "") for x in self.cells.get(r, {}).values()):
            if any(shown(self.cells[r].get(k, {})) in hidden for k, hidden in rules):
                out.add(r)
            r += 1
        return out

    def save(self) -> None:
        charts = self.sheet.get("charts") or []
        if self.rows and self.cols:
            self.table()
        for x in charts:
            self.chart(x)

    def start(self, w: float, h: float) -> None:
        self.c.page(w, h)
        small = Style(size=8, color=SOFT)
        self.c.label(MARGIN, MARGIN - 8, self.name, replace(small, bold=True), room=w - 2 * MARGIN - 40)
        self.c.label(w - MARGIN, h - MARGIN + 14, str(self.c.number), small, "right")

    def table(self) -> None:
        total = sum(self.wide)
        w, h = A4 if total <= A4[0] - 2 * MARGIN else A4[::-1]
        room, free = w - 2 * MARGIN, h - 2 * MARGIN
        k = between(room / total if total else 1, 0.6, 1)
        bands, at = [[]], 0.0                            # columns of each page
        for c, x in enumerate(self.wide):
            if bands[-1] and at + x * k > room + 0.5:
                bands.append([])
                at = 0
            bands[-1].append(c)
            at += x * k
        frozen = list(range(min((self.sheet.get("freeze") or {}).get("rows") or 0, self.rows, 10)))
        top = sum(self.tall[r] for r in frozen) * k
        if top > free / 2:
            frozen, top = [], 0
        pages, at = [[]], 0.0
        for r, x in enumerate(self.tall):
            if pages[-1] and at + x * k > free + 0.5:
                pages.append([*frozen])
                at = top
            pages[-1].append(r)
            at += x * k
        for rows in pages:
            for cols in bands:
                self.start(w, h)
                self.sheet_page(rows, cols, k)

    def sheet_page(self, rows: list[int], cols: list[int], k: float) -> None:
        xs, ys, x, y = {}, {}, MARGIN, MARGIN
        for c in cols:
            xs[c] = x
            x += self.wide[c] * k
        for r in rows:
            ys[r] = y
            y += self.tall[r] * k
        plain = self.sheet.get("plain")
        texts, borders, done = [], [], set()
        for r in rows:
            for c in cols:
                if not self.wide[c] or not self.tall[r]:
                    continue
                z = self.merged.get((r, c))
                if z:
                    if z in done:
                        continue
                    done.add(z)
                r1, c1, r2, c2 = z or (r, c, r, c)
                cell = self.cells.get(r1, {}).get(c1, {})
                w = sum(self.wide[i] for i in cols if c1 <= i <= c2) * k
                h = sum(self.tall[i] for i in rows if r1 <= i <= r2 and i in ys) * k
                s = self.look.style(r1, c1, cell)
                box = (xs[c], ys[r], w, h)
                self.c.rect(*box, fill=s.get("bg"), stroke=None if plain or s.get("bg") else "#e3e8ef", width=0.4)
                if s.get("border"):
                    borders.append((box, s))
                if cell.get("v") not in (None, "") or self.checked(r1, c1):
                    texts.append((r, c, box, cell, s, bool(z)))
        for r, c, box, cell, s, joined in texts:
            self.words(r, c, box, cell, s, k, cols, joined)
        for (x, y, w, h), s in borders:
            sides = "trbl" if s["border"] is True else str(s["border"])
            width = {"thick": 1.6}.get(s.get("bs"), 0.6)
            for side, line in (("t", (x, y, x + w, y)), ("r", (x + w, y, x + w, y + h)),
                               ("b", (x, y + h, x + w, y + h)), ("l", (x, y, x, y + h))):
                if side in sides:
                    self.c.line(*line, s.get("bc") or "#17202e", width, (3, 2) if s.get("bs") == "dash" else ())

    def checked(self, r: int, c: int) -> bool:
        return any(z[0] <= r <= z[2] and z[1] <= c <= z[3] for z in self.look.checks)

    def words(self, r: int, c: int, box: tuple, cell: dict, s: dict, k: float, cols: list[int], joined: bool) -> None:
        x, y, w, h = box
        v = cell.get("v")
        check = self.checked(r, c)
        text = ("☑" if v is True else "☐") if check and not isinstance(v, str) else shown(cell)
        size = between(s.get("size"), 5, 100, 10) * k
        found = re.match(r'=HYPERLINK\("((?:https?://|mailto:)[^"]+)"', str(cell.get("f") or ""), re.I)
        link = found[1] if found else ""
        style = Style(font=family(s.get("font")), size=size, bold=bool(s.get("b")), italic=bool(s.get("i")),
                      under=bool(s.get("u") or link), strike=bool(s.get("s")),
                      color=s.get("color") or (LINK if link else "#17202e"), link=link)
        real = isinstance(v, (int, float)) and not isinstance(v, bool)
        align = s.get("align") or ("center" if isinstance(v, bool) or check else "right" if real else "left")
        pad, wide = 3 * k, self.c.width(text, style)
        if real and wide > w - 2 * pad:                  # a number is never cut: it gets smaller
            style = replace(style, size=max(2, size * (w - 2 * pad) / wide))
            wide = self.c.width(text, style)
        lines = [text]
        if "\n" in text or s.get("wrap") and wide > w - 2 * pad:
            flow = Flow(self.c, None)
            lines = ["".join(a.text for a in line if a.kind != "br")
                     for line, _end in flow.lines(flow.words(text, style), max(5, w - 2 * pad))]
        leading = style.size * 1.25
        full = leading * len(lines)
        va = s.get("va") or ("top" if s.get("wrap") else "middle")
        top = {"top": y + 2 * k, "bottom": y + h - full - 2 * k}.get(va, y + (h - full) / 2)
        left, room = x, w
        if len(lines) == 1 and wide > w - 2 * pad and not joined and align == "left":
            for n in cols[cols.index(c) + 1:]:           # a text runs over the empty cells that follow
                if room >= wide + 2 * pad or self.cells.get(r, {}).get(n, {}).get("v") not in (None, "") or (
                        (r, n) in self.merged):
                    break
                room += self.wide[n] * k
        turn = between(s.get("rot"), -90, 90)
        anchor = {"right": left + w - pad, "center": left + w / 2}.get(align, left + pad)
        with self.c.pdf.local_context(), self.c.pdf.rect_clip(left, y, room, h):
            if turn:
                with self.c.pdf.rotation(turn, x + w / 2, y + h / 2):
                    self.c.label(x + w / 2, y + h / 2 + style.size * 0.35, " ".join(lines), style, "center")
                return
            for i, line in enumerate(lines):
                self.c.label(anchor, top + i * leading + style.size * 0.95, line, style, align)

    def chart(self, x: dict) -> None:
        """Each chart has a page of its own, large enough to be read."""
        r1, c1, r2, c2 = corners(x["range"])
        r2 = min(r2, r1 + 500, max(self.cells, default=0))

        def cell(r, c):
            return self.cells.get(r, {}).get(c, {})

        def num(r, c):
            v = cell(r, c).get("v")
            return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
        one = c1 == c2
        head = r2 > r1 and num(r1, c1 if one else c1 + 1) is None
        top = r1 + 1 if head else r1
        named = not one and (head or num(top, c1) is None or x["type"] == "scatter"
                             or is_date((cell(top, c1).get("s") or {}).get("fmt")))
        rows = range(top, r2 + 1)
        series = []
        for c in range(c1 + 1 if named else c1, c2 + 1):
            values = [num(r, c) for r in rows]
            if any(v is not None for v in values):
                series.append((shown(cell(r1, c)) if head else f"Série {len(series) + 1}", values))
        if not series:
            return
        w, h = A4[::-1]
        self.start(w, h)
        k = min((w - 2 * MARGIN) / x["w"], (h - 2 * MARGIN) / x["h"], 1.5)
        chart(self.c, ((w - x["w"] * k) / 2, MARGIN, x["w"] * k, x["h"] * k), x["type"],
              [shown(cell(r, c1)) if named else str(i + 1) for i, r in enumerate(rows)], series,
              [num(r, c1) for r in rows], str(x.get("title") or ""), size=10)


def dump(content: dict, ctx, title: str, pages: int | None = None) -> tuple[bytes, set[str]]:
    c = Canvas(title, pages)
    try:
        for sheet in [s for s in content["sheets"] if not s.get("hidden")] or content["sheets"]:
            Painter(c, sheet, f"{title} — {sheet['name']}").save()
    except Full:
        pass
    if not c.number:
        c.page(*A4)
    return c.output(), c.lost
