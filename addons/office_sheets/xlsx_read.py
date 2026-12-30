""".xlsx and .csv files → content of the editor."""
from __future__ import annotations

import csv
import datetime as dt
import io
import re
import warnings

from openpyxl import load_workbook
from openpyxl.styles.colors import COLOR_INDEX
from openpyxl.worksheet.formula import ArrayFormula, DataTableFormula

from . import rules
from .book import (
    MAX_CELLS,
    MAX_COLS,
    MAX_ROWS,
    MAX_SHEETS,
    RANGE,
    col_index,
    col_name,
    corners,
    from_rows,
    serial,
)

# Office colours (light 1, dark 1, light 2, dark 2, accents 1 to 6), used when the file has no theme.
THEME = ["FFFFFF", "000000", "EEECE1", "1F497D", "4F81BD", "C0504D", "9BBB59", "8064A2", "4BACC6", "F79646"]


def theme_of(book) -> list[str]:
    raw = (book.loaded_theme or b"").decode("utf-8", "replace")
    found = dict(re.findall(r"<a:(lt1|dk1|lt2|dk2|accent[1-6])>\s*"
                            r"<a:(?:srgbClr val|sysClr[^>]*lastClr)=\"([0-9A-Fa-f]{6})\"", raw))
    names = ["lt1", "dk1", "lt2", "dk2", *(f"accent{i}" for i in range(1, 7))]
    return [found.get(n, d) for n, d in zip(names, THEME, strict=True)]


def _color(c, theme: list[str]) -> str | None:
    if c is None:
        return None
    base = None
    if c.type == "rgb" and isinstance(c.rgb, str) and len(c.rgb) == 8:
        base = c.rgb[2:]
    elif c.type == "theme" and c.theme < len(theme):
        base = theme[c.theme]
    elif c.type == "indexed" and c.indexed < len(COLOR_INDEX) and c.indexed < 64:
        base = COLOR_INDEX[c.indexed][2:]
    if not base:
        return None
    tint = c.tint or 0
    parts = [int(base[i:i + 2], 16) for i in (0, 2, 4)]
    parts = [round(p + (255 - p) * tint if tint > 0 else p * (1 + tint)) for p in parts]
    return "#" + "".join(f"{max(0, min(255, p)):02x}" for p in parts)


def _style(cell, theme, normal: float, family: str) -> dict:
    out: dict = {}
    f = cell.font
    if f.b:
        out["b"] = True
    if f.i:
        out["i"] = True
    if f.u:
        out["u"] = True
    if f.strike:
        out["s"] = True
    if f.sz and abs(f.sz - normal) > 0.4:
        out["size"] = round(f.sz)
    if f.name and f.name not in (family, "Calibri", "Arial"):
        out["font"] = f.name[:60]
    color = _color(f.color, theme)
    if color and color != "#000000":
        out["color"] = color
    if cell.fill.fill_type == "solid":
        bg = _color(cell.fill.fgColor, theme)
        if bg and bg != "#ffffff":
            out["bg"] = bg
    a = cell.alignment
    if a.horizontal in ("left", "right", "center"):
        out["align"] = a.horizontal
    if a.horizontal == "centerContinuous":
        out["align"] = "center"
    if a.wrap_text:
        out["wrap"] = True
    if a.vertical in ("top", "bottom") and not (a.vertical == "top" and a.wrap_text):
        out["va"] = a.vertical
    if a.textRotation and a.textRotation != 255:         # 91 to 180: from 1 to 90 degrees downwards
        out["rot"] = 90 - a.textRotation if a.textRotation > 90 else a.textRotation
    b = cell.border
    sides = "".join(k for k, x in zip("trbl", (b.top, b.right, b.bottom, b.left), strict=True) if x and x.style)
    if sides:
        line = next(x for x in (b.top, b.right, b.bottom, b.left) if x and x.style)
        out["border"] = True if len(sides) >= 3 else sides
        if line.style in ("medium", "thick"):
            out["bs"] = "thick"
        elif "ash" in line.style:
            out["bs"] = "dash"
        ink = _color(line.color, theme)
        if ink and ink != "#000000":
            out["bc"] = ink
    if cell.number_format and cell.number_format != "General":
        out["fmt"] = "dd/mm/yyyy" if cell.number_format == "mm-dd-yy" else cell.number_format
    return out


def _value(v):
    if isinstance(v, (dt.datetime, dt.date, dt.time, dt.timedelta)):
        return serial(v)
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    return str(v)


def _charts(ws) -> list[dict]:
    kinds = {"barChart": "bar", "bar3DChart": "bar", "lineChart": "line", "areaChart": "area", "pieChart": "pie",
             "doughnutChart": "donut", "scatterChart": "scatter"}
    out = []
    for ch in getattr(ws, "_charts", []):
        kind = kinds.get(ch.tagname)
        if kind == "bar":
            kind = "hbar" if ch.barDir == "bar" else "stack" if ch.grouping == "stacked" else "bar"
        refs = []
        for s in ch.ser:
            values, labels = (s.yVal, s.xVal) if kind == "scatter" else (s.val, s.cat)
            for part in (values and values.numRef, labels and (labels.strRef or labels.numRef),
                         s.tx and getattr(s.tx, "strRef", None)):
                if part and part.f:
                    sheet, _, area = part.f.rpartition("!")
                    if sheet.strip("'").replace("''", "'") != ws.title:
                        refs = None
                        break
                    refs.append(area.replace("$", ""))
            if refs is None:
                break
        if not kind or not refs or not all(RANGE.match(r) for r in refs):
            continue                                     # other kinds stay in the original file only
        box = [corners(r) for r in refs]
        r1, c1 = min(b[0] for b in box), min(b[1] for b in box)
        r2, c2 = max(b[2] for b in box), max(b[3] for b in box)
        title = ""
        try:
            title = "".join(r.t for p in ch.title.tx.rich.p for r in p.r or [])
        except (AttributeError, TypeError):
            pass
        at = getattr(ch.anchor, "_from", None)
        out.append({"id": f"x{len(out)}", "type": kind, "title": title,
                    "range": f"{col_name(c1)}{r1 + 1}:{col_name(c2)}{r2 + 1}",
                    "x": 60 + (at.col if at else 4) * 90, "y": 40 + (at.row if at else 2) * 24, "w": 440, "h": 270})
    return out


def load(data: bytes, ctx) -> dict:
    with warnings.catch_warnings():                      # parts openpyxl does not keep: they stay in the original file
        warnings.simplefilter("ignore")
        book = load_workbook(io.BytesIO(data))
        values = load_workbook(io.BytesIO(data), data_only=True)
    theme = theme_of(book)
    normal = (book._fonts[0].sz if len(book._fonts) else None) or 11
    family = (book._fonts[0].name if len(book._fonts) else None) or ""
    sheets, total = [], 0
    for ws in book.worksheets[:MAX_SHEETS]:
        known = values[ws.title]
        cells: dict[str, dict] = {}
        last_r = last_c = 0
        for (r, c), cell in ws._cells.items():
            v = cell.value
            out: dict = {}
            if isinstance(v, ArrayFormula):
                v = v.text if str(v.text).startswith("=") else f"={v.text}"
                formula = True
            elif isinstance(v, DataTableFormula):
                formula, v = False, known.cell(r, c).value
            else:
                formula = cell.data_type == "f"
            if formula:
                out["f"] = v.replace("_xlfn._xlws.", "").replace("_xlfn.", "")
                saved = _value(known.cell(r, c).value)
                if saved is not None:
                    out["v"] = saved
            elif v is not None and v != "":
                out["v"] = _value(v)
            if cell.has_style:
                style = _style(cell, theme, normal, family)
                if style:
                    out["s"] = style
            if cell.comment is not None and (cell.comment.text or "").strip():
                out["n"] = cell.comment.text.strip()[:2000]
            if not out:
                continue
            if r > MAX_ROWS or c > MAX_COLS:
                if "v" in out or "f" in out:
                    raise ValueError("too large")
                continue                                 # formats spread over whole empty columns
            cells[cell.coordinate] = out
            last_r, last_c = max(last_r, r), max(last_c, c)
        total += len(cells)
        if total > MAX_CELLS:
            raise ValueError("too large")
        sheet = {"name": ws.title, "rows": max(200, last_r + 50), "cols": max(26, last_c + 2), "cells": cells}
        widths = {}
        for d in ws.column_dimensions.values():
            if d.width and d.customWidth:
                for i in range(d.min or 0, min(d.max or 0, sheet["cols"]) + 1):
                    if i:
                        widths[col_name(i - 1)] = min(800, round(d.width * 7))
        heights = {str(r): min(600, round(d.height * 4 / 3)) for r, d in ws.row_dimensions.items()
                   if d.height and r <= sheet["rows"]}
        merges = [m.coord for m in ws.merged_cells.ranges if m.max_row <= sheet["rows"] and m.max_col <= sheet["cols"]]
        sheet |= {"widths": widths, "heights": heights, "merges": merges, "charts": _charts(ws)}
        if ws.freeze_panes:
            m = re.match(r"([A-Z]+)(\d+)", ws.freeze_panes)
            sheet["freeze"] = {"rows": int(m[2]) - 1, "cols": col_index(m[1])}
        if ws.auto_filter.ref and RANGE.match(ws.auto_filter.ref):
            sheet["filter"] = {"row": corners(ws.auto_filter.ref)[0] + 1, "hidden": {}}
        filtered = corners(ws.auto_filter.ref) if "filter" in sheet else (0, 0, -1, 0)
        rows = [r for r, d in ws.row_dimensions.items()
                if d.hidden and not d.outlineLevel and r <= sheet["rows"] and not filtered[0] < r - 1 <= filtered[2]]
        cols = [col_name(i - 1) for d in ws.column_dimensions.values() if d.hidden and not d.outlineLevel
                for i in range(d.min or 0, min(d.max or 0, sheet["cols"]) + 1) if i]
        if rows or cols:
            sheet["hide"] = {"rows": sorted(rows), "cols": cols}
        if groups := _groups(ws, sheet):
            sheet["groups"] = groups
        sheet |= rules.read(ws, lambda c: _color(c, theme))
        if tab := _color(ws.sheet_properties.tabColor, theme):
            sheet["color"] = tab
        if ws.sheet_state != "visible":
            sheet["hidden"] = True
        if ws.sheet_view.showGridLines is False:
            sheet["plain"] = True
        sheets.append(sheet)
    if not sheets:
        raise ValueError("no sheet")
    names = {}
    for name, d in book.defined_names.items():
        where, _, zone = (d.attr_text or "").rpartition("!")
        if where and not d.hidden and RANGE.match(bare := zone.replace("$", "")):
            names[name] = f"{where}!{bare}"
    return {"sheets": sheets, **({"names": names} if names else {})}


def _groups(ws, sheet: dict) -> list[dict]:
    """Outline levels → one group per run of rows or columns."""
    rows = {r: (d.outlineLevel, d.hidden) for r, d in ws.row_dimensions.items() if d.outlineLevel}
    cols = {i: (d.outlineLevel, d.hidden) for d in ws.column_dimensions.values() if d.outlineLevel
            for i in range(d.min or 0, min(d.max or 0, sheet["cols"]) + 1)}
    out: list[dict] = []
    for axis, levels in (("r", rows), ("c", cols)):
        for depth in range(1, 1 + max((v[0] for v in levels.values()), default=0)):
            run: list[int] = []
            for i in [*sorted(k for k, v in levels.items() if v[0] >= depth), None]:
                if run and i != run[-1] + 1:
                    a, b = run[0], run[-1]
                    out.append({"id": f"g{len(out)}", "axis": axis,
                                "range": f"A{a}:A{b}" if axis == "r" else f"{col_name(a - 1)}1:{col_name(b - 1)}1",
                                "closed": all(levels[k][1] for k in run)})
                    run = []
                if i is not None:
                    run.append(i)
    return out[:200]


def load_csv(data: bytes, ctx) -> dict:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", "replace")
    head = text[:5000]
    sep = max(";,\t", key=lambda s: head.count(s))
    rows = list(csv.reader(io.StringIO(text), delimiter=sep))
    sheet = from_rows(rows)
    # A file received from outside never brings live formulas.
    for cell in sheet["cells"].values():
        if "f" in cell:
            cell["v"] = cell.pop("f")
    return {"sheets": [sheet]}
