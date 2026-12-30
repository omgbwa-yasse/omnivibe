"""Rules of a sheet (frontend sheet/rules.ts) ↔ conditional formats and data validation of the .xlsx format."""
from __future__ import annotations

import re

from .book import COLOR, RANGE, col_name, corners

LISTS = ("cf", "dv", "bands", "groups", "protect")
CF = {"gt", "lt", "ge", "le", "eq", "ne", "between", "text", "notext", "starts", "ends", "empty", "filled", "dup",
      "unique", "today", "before", "after", "top", "bottom", "formula", "scale"}
DV = {"list", "check", "number", "integer", "date", "email", "url", "length"}
COMPARE = {"gt": ">", "lt": "<", "ge": ">=", "le": "<=", "eq": "==", "ne": "!="}
READ = {"greaterThan": "gt", "lessThan": "lt", "greaterThanOrEqual": "ge", "lessThanOrEqual": "le", "equal": "eq",
        "notEqual": "ne", "between": "between"}


def validate(sheet: dict) -> None:
    for key in LISTS:
        items = sheet.get(key) or []
        if not isinstance(items, list) or len(items) > 500:
            raise ValueError(key)
        for x in items:
            if not isinstance(x, dict) or not RANGE.match(str(x.get("range"))) or not isinstance(x.get("id"), str):
                raise ValueError(f"{key} range")
            corners(x["range"])
            if any(x.get(k) and not COLOR.match(str(x[k])) for k in ("bg", "color")):
                raise ValueError(f"{key} color")
            if key == "cf" and x.get("kind") not in CF or key == "dv" and x.get("kind") not in DV:
                raise ValueError(f"{key} kind")
            if x.get("kind") == "scale" and not all(COLOR.match(str(x.get(k) or "#ffffff")) for k in "ab"):
                raise ValueError("scale color")
            if key == "dv" and not all(isinstance(v, str) for v in x.get("list") or []):
                raise ValueError("dv list")
    if sheet.get("color") and not COLOR.match(str(sheet["color"])):
        raise ValueError("tab color")
    hide = sheet.get("hide") or {}
    if not all(isinstance(r, int) for r in hide.get("rows") or []) or not all(
            re.fullmatch(r"[A-Z]{1,3}", str(c)) for c in hide.get("cols") or []):
        raise ValueError("hidden rows")


def _operand(raw) -> str | float:
    raw = str(raw or "").strip()
    if raw.startswith("="):
        return raw
    try:
        return float(re.sub(r"[\s\u00a0\u202f]", "", raw).replace(",", "."))
    except ValueError:
        return '="' + raw.replace('"', '""') + '"'


def mixed(color: str, t: float) -> str:
    """Colour lightened towards white."""
    return "#" + "".join(f"{round(int(color[i:i + 2], 16) * (1 - t) + 255 * t):02x}" for i in (1, 3, 5))


def dark(color: str) -> bool:
    r, g, b = ((int(color[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b <= 0.3


def write(book, ws, sheet: dict) -> None:
    for x in sheet.get("cf") or []:
        kind, zone = x["kind"], corners(x["range"])
        look = {k: v for k, v in (("bg_color", x.get("bg")), ("font_color", x.get("color")), ("bold", x.get("bold")))
                if v}
        fmt = {"format": book.add_format(look)}
        first = f"{col_name(zone[1])}{zone[0] + 1}"
        if kind == "scale":
            rule = {"type": "2_color_scale", "min_color": x.get("a") or "#ffffff", "max_color": x.get("b") or "#57bb8a"}
        elif kind in COMPARE:
            rule = {"type": "cell", "criteria": COMPARE[kind], "value": _operand(x.get("a")), **fmt}
        elif kind == "between":
            rule = {"type": "cell", "criteria": "between", "minimum": _operand(x.get("a")),
                    "maximum": _operand(x.get("b")), **fmt}
        elif kind in ("text", "notext", "starts", "ends"):
            rule = {"type": "text", "value": str(x.get("a") or ""), **fmt, "criteria": {
                "text": "containing", "notext": "not containing", "starts": "begins with", "ends": "ends with"}[kind]}
        elif kind in ("empty", "filled", "dup", "unique"):
            rule = {"type": {"empty": "blanks", "filled": "no_blanks", "dup": "duplicate", "unique": "unique"}[kind],
                    **fmt}
        elif kind in ("top", "bottom"):
            try:
                n = max(1, min(1000, int(float(x.get("a") or 10))))
            except ValueError:
                n = 10
            rule = {"type": kind, "value": n, **fmt}
        elif kind == "formula":
            rule = {"type": "formula", "criteria": x.get("a") or "=FALSE", **fmt}
        else:
            test = {"today": f"INT({first})=TODAY()", "before": f"INT({first})<TODAY()",
                    "after": f"INT({first})>TODAY()"}[kind]
            rule = {"type": "formula", "criteria": f"=AND(ISNUMBER({first}),{test})", **fmt}
        ws.conditional_format(*zone, rule)
    for x in sheet.get("bands") or []:
        r1, c1, r2, c2 = corners(x["range"])
        head = x.get("head") is not False
        light = book.add_format({"bg_color": mixed(x["color"], 0.86)})
        if head:
            ws.conditional_format(r1, c1, r1, c2, {"type": "formula", "criteria": "=TRUE", "format": book.add_format(
                {"bg_color": x["color"], "bold": True, "font_color": "#ffffff" if dark(x["color"]) else "#17202e"})})
        if r2 > r1:
            odd = 0 if (r1 + (3 if head else 2)) % 2 == 0 else 1
            ws.conditional_format(r1 + (1 if head else 0), c1, r2, c2,
                                  {"type": "formula", "criteria": f"=MOD(ROW(),2)={odd}", "format": light})
    for x in sheet.get("dv") or []:
        zone, kind = corners(x["range"]), x["kind"]
        first = f"{col_name(zone[1])}{zone[0] + 1}"
        low, high = x.get("a"), x.get("b")
        rule: dict = {"ignore_blank": True, "error_type": "stop" if x.get("strict") else "warning"}
        if x.get("help"):
            rule |= {"input_message": str(x["help"])[:255], "error_message": str(x["help"])[:255]}
        if kind in ("list", "check"):
            items = ["TRUE", "FALSE"] if kind == "check" else x.get("list") or []
            if len(items) == 1 and RANGE.match(items[0]):
                r1, c1, r2, c2 = corners(items[0])
                source: str | list = f"=${col_name(c1)}${r1 + 1}:${col_name(c2)}${r2 + 1}"
            else:
                source = [i.replace(",", " ") for i in items]
                while source and len(",".join(source)) > 255:   # limit of the format
                    source.pop()
            rule |= {"validate": "list", "source": source}
        elif kind in ("email", "url"):
            test = f'AND(ISNUMBER(FIND("@",{first})),ISNUMBER(FIND(".",{first})))' if kind == "email" else (
                f'LEFT({first},4)="http"')
            rule |= {"validate": "custom", "value": f"={test}"}
        else:
            rule["validate"] = {"number": "decimal", "integer": "integer", "date": "decimal", "length": "length"}[kind]
            if low is None and high is None:
                low = 0 if kind == "length" else -1e15
            if low is not None and high is not None:
                rule |= {"criteria": "between", "minimum": low, "maximum": high}
            else:
                rule |= {"criteria": ">=" if high is None else "<=", "value": high if low is None else low}
        ws.data_validation(*zone, rule)


def _plain(raw) -> str:
    """Operand of a rule read in a file: a number, a text between quotes, or a formula."""
    raw = str(raw or "").strip()
    if re.fullmatch(r"-?\d+(\.\d+)?", raw):
        return raw.removesuffix(".0")
    if m := re.fullmatch(r'"((?:[^"]|"")*)"', raw):
        return m[1].replace('""', '"')
    return f"={raw}"


def read(ws, color_of) -> dict:
    """What openpyxl gives of the rules of a sheet; the kinds the editor does not have are left out."""
    cf, dv = [], []

    def ranges(sqref) -> list[str]:
        return [str(r) for r in str(sqref).split() if RANGE.match(str(r))]
    for zone in ws.conditional_formatting:
        for rule in zone.rules:
            item: dict = {}
            f = rule.formula or []
            if rule.type == "cellIs" and rule.operator in READ and f:
                item = {"kind": READ[rule.operator], "a": _plain(f[0])}
                if rule.operator == "between" and len(f) > 1:
                    item["b"] = _plain(f[1])
            elif rule.type in ("containsText", "notContainsText", "beginsWith", "endsWith") and rule.text:
                item = {"kind": {"containsText": "text", "notContainsText": "notext", "beginsWith": "starts",
                                 "endsWith": "ends"}[rule.type], "a": rule.text}
            elif rule.type in ("containsBlanks", "notContainsBlanks", "duplicateValues", "uniqueValues"):
                item = {"kind": {"containsBlanks": "empty", "notContainsBlanks": "filled", "duplicateValues": "dup",
                                 "uniqueValues": "unique"}[rule.type]}
            elif rule.type == "top10" and rule.rank and not rule.percent:
                item = {"kind": "bottom" if rule.bottom else "top", "a": str(rule.rank)}
            elif rule.type == "expression" and f:
                item = {"kind": "formula", "a": f"={f[0]}"}
            elif rule.type == "colorScale" and rule.colorScale and len(rule.colorScale.color) >= 2:
                a, b = (color_of(c) for c in (rule.colorScale.color[0], rule.colorScale.color[-1]))
                if a and b:
                    item = {"kind": "scale", "a": a, "b": b}
            if not item:
                continue
            if rule.dxf is not None and item["kind"] != "scale":
                fill, font = rule.dxf.fill, rule.dxf.font
                if fill is not None:                     # in these styles, the fill colour is the « background » one
                    for c in (fill.bgColor, fill.fgColor):
                        bg = color_of(c) if c is not None and c.value not in ("00000000", 0) else None
                        if bg:
                            item["bg"] = bg
                            break
                if font is not None:
                    if ink := color_of(font.color):
                        item["color"] = ink
                    if font.b:
                        item["bold"] = True
            for r in ranges(zone.sqref):
                cf.append({"id": f"cf{len(cf)}", "range": r, **item})
    kinds = {"decimal": "number", "whole": "integer", "date": "date", "textLength": "length"}
    for x in ws.data_validations.dataValidation if ws.data_validations else []:
        item = {}
        one = str(x.formula1 or "")
        if x.type == "list":
            if m := re.fullmatch(r'"(.*)"', one, re.S):
                items = [i.strip() for i in m[1].split(",") if i.strip()]
                item = {"kind": "check"} if [i.upper() for i in items] == ["TRUE", "FALSE"] else {
                    "kind": "list", "list": items}
            elif RANGE.match(bare := one.replace("$", "").lstrip("=")):
                item = {"kind": "list", "list": [bare]}
        elif x.type in kinds:
            def number(raw):
                return float(raw) if re.fullmatch(r"-?\d+(\.\d+)?(E[-+]?\d+)?", str(raw or ""), re.I) else None
            low, high = number(one), number(x.formula2)
            limits = {"between": (low, high), None: (low, high), "greaterThanOrEqual": (low, None),
                      "greaterThan": (low, None), "lessThanOrEqual": (None, low), "lessThan": (None, low),
                      "equal": (low, low)}.get(x.operator)
            if limits:
                item = {"kind": kinds[x.type],
                        **{k: int(v) if v == int(v) else v for k, v in zip("ab", limits, strict=True)
                                                 if v is not None and v != -1e15}}
        if not item:
            continue
        if x.errorStyle in (None, "stop"):
            item["strict"] = True
        if x.prompt:
            item["help"] = x.prompt[:200]
        for r in ranges(x.sqref):
            dv.append({"id": f"dv{len(dv)}", "range": r, **item})
    return {k: v[:500] for k, v in (("cf", cf), ("dv", dv)) if v}
