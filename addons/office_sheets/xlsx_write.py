"""Content of the editor → .xlsx and .csv files. Computed values are written with the formulas, so that phones and
previews show them without computing."""
from __future__ import annotations

import csv
import io
import re

import xlsxwriter

from . import rules
from .book import RANGE, col_index, corners, grid, lines, text_of

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
# Functions added to the format after 2007: files must carry them with a prefix.
RECENT = re.compile(r"\b(IFS|IFNA|SWITCH|MAXIFS|MINIFS|ISOWEEKNUM|XLOOKUP|TEXTJOIN|CONCAT|STDEV\.[SP]"
                    r"|VAR\.[SP]|MODE\.SNGL|PERCENTILE\.INC|QUARTILE\.INC|RANK\.EQ)\(")
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
KIND = {"bar": {"type": "column"}, "stack": {"type": "column", "subtype": "stacked"}, "hbar": {"type": "bar"},
        "line": {"type": "line"}, "area": {"type": "area"}, "scatter": {"type": "scatter"}, "pie": {"type": "pie"},
        "donut": {"type": "doughnut"}}
VALIGN = {"top": "top", "middle": "vcenter", "bottom": "bottom"}
SIDES = {"t": "top", "r": "right", "b": "bottom", "l": "left"}


def _format(s: dict) -> dict:
    out: dict = {"valign": VALIGN.get(s.get("va")) or ("top" if s.get("wrap") else "vcenter")}
    for ours, theirs in (("b", "bold"), ("i", "italic"), ("s", "font_strikeout"), ("wrap", "text_wrap"),
                         ("color", "font_color"), ("bg", "bg_color"), ("align", "align"), ("fmt", "num_format"),
                         ("size", "font_size"), ("font", "font_name"), ("rot", "rotation")):
        if s.get(ours):
            out[theirs] = s[ours]
    if s.get("u"):
        out["underline"] = 1
    border = s.get("border")
    line = {"thick": 5, "dash": 3}.get(s.get("bs"), 1)
    if border is True:
        out["border"] = line
    elif border:
        out |= {SIDES[k]: line for k in border if k in SIDES}
    if border and s.get("bc"):
        out["border_color"] = s["bc"]
    return out


def _recent(formula: str) -> str:
    # Texts between quotes are left alone.
    return "".join(p if p.startswith('"') else RECENT.sub(r"_xlfn.\1(", p)
                   for p in re.split(r'("(?:[^"]|"")*")', formula))


def _chart(book, ws, sheet: dict, chart: dict, cells: dict) -> None:
    r1, c1, r2, c2 = corners(chart["range"])

    def number(r, c):
        v = cells.get(r, {}).get(c, {}).get("v")
        return isinstance(v, (int, float)) and not isinstance(v, bool)

    one = c1 == c2
    head = r2 > r1 and not number(r1, c1 if one else c1 + 1)
    top = r1 + 1 if head else r1
    fmt = (cells.get(top, {}).get(c1, {}).get("s") or {}).get("fmt") or ""
    named = not one and (head or not number(top, c1) or bool(re.search("[ymd]", fmt)))
    kind = KIND.get(chart["type"], KIND["bar"])
    round_ = kind["type"] in ("pie", "doughnut")
    out = book.add_chart(dict(kind))
    named = named or chart["type"] == "scatter" and not one
    name, n = sheet["name"], 0
    for c in range(c1 + 1 if named else c1, c2 + 1):
        if not any(number(r, c) for r in range(top, r2 + 1)) or n == 8 or (round_ and n):
            continue
        serie = {"values": [name, top, c, r2, c]}
        if named:
            serie["categories"] = [name, top, c1, r2, c1]
        if head:
            serie["name"] = [name, r1, c]
        if chart["type"] == "line":
            serie["line"] = {"color": SERIES[n], "width": 2}
        elif chart["type"] == "scatter":
            serie["marker"] = {"type": "circle", "size": 7, "fill": {"color": SERIES[n]},
                               "border": {"color": "#ffffff"}}
        elif round_:
            serie["points"] = [{"fill": {"color": x}} for x in SERIES]
            serie["data_labels"] = {"percentage": True}
        else:
            serie["fill"] = {"color": SERIES[n]}
        out.add_series(serie)
        n += 1
    if not n:
        return
    out.set_title({"name": chart["title"]} if chart.get("title") else {"none": True})
    out.set_legend({"position": "bottom"} if n > 1 or round_ else {"none": True})
    out.set_size({"width": chart["w"], "height": chart["h"]})
    ws.insert_chart(0, 0, out, {"x_offset": max(0, chart["x"] - 46), "y_offset": max(0, chart["y"] - 24)})


def dump(content: dict, ctx, title: str) -> bytes:
    out = io.BytesIO()
    book = xlsxwriter.Workbook(out, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False,
                                     "nan_inf_to_errors": True, "default_format_properties": {"font_size": 10}})
    book.set_properties({"title": title})
    formats: dict[str, object] = {}

    def style(s: dict | None):
        if not s:
            return None
        key = repr(sorted(s.items()))
        if key not in formats:
            formats[key] = book.add_format({"font_size": 10, **_format(s)})
        return formats[key]

    visible = [s for s in content["sheets"] if not s.get("hidden")]
    for sheet in content["sheets"]:
        ws = book.add_worksheet(sheet["name"])
        cells = grid(sheet)
        _axes(ws, sheet)
        if sheet.get("color"):
            ws.set_tab_color(sheet["color"])
        if sheet.get("hidden") and visible:
            ws.hide()
        if sheet.get("plain"):
            ws.hide_gridlines(2)
        covered = {}
        for m in sheet.get("merges") or []:
            r1, c1, r2, c2 = corners(m)
            covered |= {(r, c): (r1, c1) for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)}
            ws.merge_range(r1, c1, r2, c2, "", style((cells.get(r1, {}).get(c1) or {}).get("s")))
        for r, row in cells.items():
            for c, cell in row.items():
                if covered.get((r, c), (r, c)) != (r, c):
                    continue
                v, f = cell.get("v"), style(cell.get("s"))
                if cell.get("n"):
                    ws.write_comment(r, c, CONTROL.sub("", cell["n"]), {"author": ""})
                if cell.get("f"):
                    ws.write_formula(r, c, _recent(cell["f"]), f, "" if v is None else v)
                elif v is None or v == "":
                    ws.write_blank(r, c, None, f)
                elif isinstance(v, bool):
                    ws.write_boolean(r, c, v, f)
                elif isinstance(v, (int, float)):
                    ws.write_number(r, c, v, f)
                else:
                    ws.write_string(r, c, v[:32767], f)
        freeze = sheet.get("freeze") or {}
        if freeze.get("rows") or freeze.get("cols"):
            ws.freeze_panes(freeze.get("rows", 0), freeze.get("cols", 0))
        if sheet.get("filter"):
            _filter(ws, sheet, cells)
        for chart in sheet.get("charts") or []:
            _chart(book, ws, sheet, chart, cells)
        rules.write(book, ws, sheet)
    if visible and visible[0] is not content["sheets"][0]:
        first = book.get_worksheet_by_name(visible[0]["name"])
        first.activate()
        first.set_first_sheet()
    for name, ref in (content.get("names") or {}).items():
        where, _, zone = ref.rpartition("!")
        if where and RANGE.match(zone):
            book.define_name(name, f"={where}!" + re.sub(r"([A-Z]+)(\d+)", r"$\1$\2", zone))
    book.close()
    return out.getvalue()


def _axes(ws, sheet: dict) -> None:
    """Sizes, hidden and grouped rows and columns: the format sets them all at once."""
    rows: dict[int, dict] = {}
    cols: dict[int, dict] = {}
    for name, w in (sheet.get("widths") or {}).items():
        cols.setdefault(col_index(name), {})["size"] = w
    for name, h in (sheet.get("heights") or {}).items():
        rows.setdefault(int(name) - 1, {})["size"] = h
    hide = sheet.get("hide") or {}
    for r in hide.get("rows") or []:
        rows.setdefault(r - 1, {})["hidden"] = True
    for c in hide.get("cols") or []:
        cols.setdefault(col_index(c), {})["hidden"] = True
    for g in sheet.get("groups") or []:
        r1, c1, r2, c2 = corners(g["range"])
        axis, first, last = (rows, r1, r2) if g.get("axis") == "r" else (cols, c1, c2)
        for i in range(first, last + 1):
            x = axis.setdefault(i, {})
            x["level"] = min(7, x.get("level", 0) + 1)
            if g.get("closed"):
                x["hidden"] = True
        if g.get("closed"):
            axis.setdefault(last + 1, {})["collapsed"] = True
    for i, x in rows.items():
        ws.set_row_pixels(i, x.pop("size", None), None, x)
    for i, x in cols.items():
        ws.set_column_pixels(i, i, x.pop("size", None), None, x)


def _filter(ws, sheet: dict, cells: dict) -> None:
    head = sheet["filter"]["row"] - 1
    titles = [c for c, x in cells.get(head, {}).items() if x.get("v") not in (None, "")]
    if not titles:
        return
    end = head
    while any(x.get("v") not in (None, "") or x.get("f") for x in cells.get(end + 1, {}).values()):
        end += 1
    ws.autofilter(head, min(titles), max(end, head), max(titles))
    for name, hidden in (sheet["filter"].get("hidden") or {}).items():
        c = col_index(name)
        if not hidden or not min(titles) <= c <= max(titles):
            continue
        shown = {text_of(cells.get(r, {}).get(c, {})) for r in range(head + 1, end + 1)} - set(hidden)
        if shown:
            ws.filter_column_list(c, sorted(x or "Blanks" for x in shown))
        for r in range(head + 1, end + 1):
            if text_of(cells.get(r, {}).get(c, {})) in hidden:
                h = (sheet.get("heights") or {}).get(str(r + 1))
                ws.set_row_pixels(r, h, None, {"hidden": True})


def dump_csv(content: dict, ctx, title: str) -> bytes:
    """First sheet, readable by Excel in French: semicolons, decimal commas, UTF-8 mark."""
    out = io.StringIO()
    csv.writer(out, delimiter=";", lineterminator="\r\n").writerows(lines(content["sheets"][0]))
    return ("\ufeff" + out.getvalue()).encode()

