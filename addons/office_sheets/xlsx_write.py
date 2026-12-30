"""Content of the editor → .xlsx and .csv files. Computed values are written with the formulas, so that phones and
previews show them without computing."""
from __future__ import annotations

import csv
import io
import re

import xlsxwriter

from .book import col_index, corners, grid, lines, text_of

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
# Functions added to the format after 2007: files must carry them with a prefix.
RECENT = re.compile(r"\b(IFS|XLOOKUP|TEXTJOIN|CONCAT|STDEV\.S|RANK\.EQ)\(")
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
KIND = {"bar": "column", "line": "line", "area": "area", "pie": "pie"}


def _format(s: dict) -> dict:
    out: dict = {"valign": "top" if s.get("wrap") else "vcenter"}
    for ours, theirs in (("b", "bold"), ("i", "italic"), ("s", "font_strikeout"), ("wrap", "text_wrap"),
                         ("color", "font_color"), ("bg", "bg_color"), ("align", "align"), ("fmt", "num_format"),
                         ("size", "font_size")):
        if s.get(ours):
            out[theirs] = s[ours]
    if s.get("u"):
        out["underline"] = 1
    if s.get("border"):
        out["border"] = 1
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
    out = book.add_chart({"type": KIND[chart["type"]]})
    name, n = sheet["name"], 0
    for c in range(c1 + 1 if named else c1, c2 + 1):
        if not any(number(r, c) for r in range(top, r2 + 1)) or n == 8 or (chart["type"] == "pie" and n):
            continue
        serie = {"values": [name, top, c, r2, c]}
        if named:
            serie["categories"] = [name, top, c1, r2, c1]
        if head:
            serie["name"] = [name, r1, c]
        if chart["type"] == "line":
            serie["line"] = {"color": SERIES[n], "width": 2}
        elif chart["type"] == "pie":
            serie["points"] = [{"fill": {"color": x}} for x in SERIES]
            serie["data_labels"] = {"percentage": True}
        else:
            serie["fill"] = {"color": SERIES[n]}
        out.add_series(serie)
        n += 1
    if not n:
        return
    out.set_title({"name": chart["title"]} if chart.get("title") else {"none": True})
    out.set_legend({"position": "bottom"} if n > 1 or chart["type"] == "pie" else {"none": True})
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

    for sheet in content["sheets"]:
        ws = book.add_worksheet(sheet["name"])
        cells = grid(sheet)
        for name, w in (sheet.get("widths") or {}).items():
            i = col_index(name)
            ws.set_column_pixels(i, i, w)
        for name, h in (sheet.get("heights") or {}).items():
            ws.set_row_pixels(int(name) - 1, h)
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
    book.close()
    return out.getvalue()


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
                ws.set_row(r, None, None, {"hidden": True})


def dump_csv(content: dict, ctx, title: str) -> bytes:
    """First sheet, readable by Excel in French: semicolons, decimal commas, UTF-8 mark."""
    out = io.StringIO()
    csv.writer(out, delimiter=";", lineterminator="\r\n").writerows(lines(content["sheets"][0]))
    return ("\ufeff" + out.getvalue()).encode()

