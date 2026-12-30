"""Content of a spreadsheet, as the editor saves it (frontend/src/components/office/sheet/model.ts):
{"sheets": [{"name", "rows", "cols", "cells": {"A1": {"v", "f", "s"}}, "widths", "heights", "merges", "freeze",
"filter", "charts", rules (rules.py), "hide", "color", "hidden", "plain", "pivot"}], "names"}.
Formulas keep the names of the .xlsx format; dates are serial numbers with a date format."""
from __future__ import annotations

import datetime as dt
import re
from typing import Any

MAX_CELLS = 200_000
MAX_ROWS = 50_000
MAX_COLS = 702                                           # up to column ZZ
MAX_SHEETS = 60
ADDRESS = re.compile(r"^([A-Z]{1,3})([1-9]\d{0,6})$")
RANGE = re.compile(r"^[A-Z]{1,3}[1-9]\d{0,6}(:[A-Z]{1,3}[1-9]\d{0,6})?$")
COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
EPOCH = dt.datetime(1899, 12, 30)


def col_index(name: str) -> int:
    n = 0
    for ch in name:
        n = n * 26 + ord(ch) - 64
    return n - 1


def col_name(i: int) -> str:
    out = ""
    i += 1
    while i:
        i, rest = divmod(i - 1, 26)
        out = chr(65 + rest) + out
    return out


def place(address: str) -> tuple[int, int]:
    m = ADDRESS.match(address)
    if not m:
        raise ValueError(f"cell address {address!r}")
    return int(m[2]) - 1, col_index(m[1])


def corners(name: str) -> tuple[int, int, int, int]:
    """« B2:C5 » → first row, first column, last row, last column."""
    a, _, b = name.partition(":")
    (r1, c1), (r2, c2) = place(a), place(b or a)
    return min(r1, r2), min(c1, c2), max(r1, r2), max(c1, c2)


def blank_sheet(name: str = "Feuille 1") -> dict:
    return {"name": name, "rows": 200, "cols": 26, "cells": {}}


def blank() -> dict:
    return {"sheets": [blank_sheet()]}


def validate(content: Any) -> None:
    from . import rules
    sheets = content.get("sheets") if isinstance(content, dict) else None
    if not isinstance(sheets, list) or not 0 < len(sheets) <= MAX_SHEETS:
        raise ValueError("sheets")
    total = 0
    for s in sheets:
        if not isinstance(s, dict) or not isinstance(s.get("name"), str) or not isinstance(s.get("cells"), dict):
            raise ValueError("sheet")
        total += len(s["cells"])
        for address, cell in s["cells"].items():
            place(address)
            if not isinstance(cell, dict) or not isinstance(cell.get("v"), (str, int, float, bool, type(None))):
                raise ValueError(address)
            style = cell.get("s") or {}
            if any(style.get(k) and not COLOR.match(str(style[k])) for k in ("color", "bg", "bc")):
                raise ValueError(f"color in {address}")
            if not isinstance(cell.get("n"), (str, type(None))):
                raise ValueError(f"note in {address}")
        for m in s.get("merges") or []:
            corners(m)
        rules.validate(s)
    names = content.get("names") or {}
    if not isinstance(names, dict) or not all(isinstance(v, str) for v in names.values()):
        raise ValueError("names")
    if total > MAX_CELLS:
        raise ValueError("too many cells")


def is_date(fmt: str | None) -> bool:
    bare = re.sub(r'"[^"]*"|\\.|\[[^\]]*\]', "", fmt or "")
    return bool(re.search(r"[dyh]", bare, re.I)) and not re.search(r"[0#]", bare)


def serial(v: dt.datetime | dt.date | dt.time | dt.timedelta) -> float | int:
    if isinstance(v, dt.time):
        n = (v.hour * 3600 + v.minute * 60 + v.second) / 86400
    elif isinstance(v, dt.timedelta):
        n = v.total_seconds() / 86400
    else:
        if not isinstance(v, dt.datetime):
            v = dt.datetime.combine(v, dt.time())
        n = (v.replace(tzinfo=None) - EPOCH).total_seconds() / 86400
    n = round(n, 9)
    return int(n) if n == int(n) else n


def text_of(cell: dict) -> str:
    """A readable value, for the search and the comparison of versions."""
    v = cell.get("v")
    if v is None:
        return ""
    if isinstance(v, bool):
        return "VRAI" if v else "FAUX"
    if isinstance(v, (int, float)):
        fmt = (cell.get("s") or {}).get("fmt")
        if is_date(fmt) and 0 <= v < 2_900_000:
            at = EPOCH + dt.timedelta(days=v)
            hours = re.search("h", re.sub(r'"[^"]*"', "", fmt), re.I)
            return at.strftime("%H:%M" if v < 1 else "%d/%m/%Y %H:%M" if hours else "%d/%m/%Y")
        if fmt and "%" in fmt:
            return f"{v * 100:.10g}%".replace(".", ",")
        return f"{v:.12g}".replace(".", ",")
    return v


def grid(sheet: dict) -> dict[int, dict[int, dict]]:
    rows: dict[int, dict[int, dict]] = {}
    for address, cell in sheet["cells"].items():
        r, c = place(address)
        rows.setdefault(r, {})[c] = cell
    return rows


def lines(sheet: dict) -> list[list[str]]:
    rows = {r: {c: text_of(x) for c, x in row.items() if x.get("v") not in (None, "")}
            for r, row in grid(sheet).items()}
    rows = {r: row for r, row in rows.items() if row}
    return [[rows.get(r, {}).get(c, "") for c in range(max(rows.get(r) or [-1]) + 1)]
            for r in range(max(rows, default=-1) + 1)]


def to_text(content: dict) -> str:
    out = []
    for s in content["sheets"]:
        body = "\n".join("\t".join(row) for row in lines(s) if any(row))
        if len(content["sheets"]) > 1 or body:
            out.append(f"{s['name']}\n{body}".strip())
    return "\n\n".join(out)


def typed(raw: str) -> dict:
    """Text of a .csv file or of a Markdown table → cell. Codes with a leading zero stay texts."""
    s = raw.strip()
    if s.startswith("=") and len(s) > 1:
        return {"f": s}
    percent = s.endswith("%")
    n = re.sub(r"[\s\u00a0\u202f]", "", s[:-1] if percent else s)
    if re.fullmatch(r"[-+]?(0|[1-9]\d*)([.,]\d+)?", n) and len(re.sub(r"\D", "", n)) <= 15:
        v = float(n.replace(",", "."))
        if percent:
            return {"v": round(v / 100, 12), "s": {"fmt": "0.00%" if re.search("[.,]", n) else "0%"}}
        return {"v": int(v) if v == int(v) else v}
    m = re.fullmatch(r"(?:(\d{2})/(\d{2})/(\d{4})|(\d{4})-(\d{2})-(\d{2}))", s)
    if m:
        d, mo, y = (m[1], m[2], m[3]) if m[1] else (m[6], m[5], m[4])
        try:
            return {"v": serial(dt.date(int(y), int(mo), int(d))), "s": {"fmt": "dd/mm/yyyy"}}
        except ValueError:
            pass
    return {"v": raw}


def from_rows(rows: list[list[str]], name: str = "Feuille 1") -> dict:
    cells = {f"{col_name(c)}{r + 1}": typed(x) for r, row in enumerate(rows) for c, x in enumerate(row) if x.strip()}
    width = max((len(r) for r in rows), default=0)
    if len(cells) > MAX_CELLS or len(rows) > MAX_ROWS or width > MAX_COLS:
        raise ValueError("too large")
    return {"name": name, "rows": max(200, len(rows) + 50), "cols": max(26, width + 2), "cells": cells}


def from_markdown(text: str) -> dict:
    """Each « ## Title » followed by a table gives a sheet; without a table, one line per row."""
    sheets, name, rows = [], "", []

    def close():
        if rows:
            taken = {s["name"].lower() for s in sheets}
            base = re.sub(r"[\[\]:*?/\\]", " ", name).strip()[:28] or "Feuille"
            title, n = base, 1
            while title.lower() in taken:
                n += 1
                title = f"{base} {n}"
            sheets.append(from_rows(rows, title))
            rows.clear()

    has_table = re.search(r"^\s*\|.*\|\s*$", text, re.M)
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("#"):
            close()
            name = s.lstrip("# ")
        elif s.startswith("|") and s.endswith("|") and len(s) > 1:
            if not re.fullmatch(r"\|[\s:|-]+\|", s):
                rows.append([re.sub(r"\*\*|`", "", c).strip().replace("\\|", "|")
                             for c in re.split(r"(?<!\\)\|", s[1:-1])])
        elif s and not has_table:
            rows.append([re.sub(r"^[-*]\s+", "", s)])
    close()
    for s in sheets:
        if has_table:                                    # the row of titles
            for address, cell in s["cells"].items():
                if address.rstrip("0123456789") + "1" == address:
                    cell["s"] = {**cell.get("s", {}), "b": True}
    return {"sheets": sheets} if sheets else blank()
