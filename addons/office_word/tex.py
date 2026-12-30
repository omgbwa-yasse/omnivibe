"""LaTeX formulas of the editor ↔ Word equations (OMML). Same small language as frontend rich/tex.ts."""
from __future__ import annotations

import re

from docx.oxml import OxmlElement
from docx.oxml.ns import nsmap, qn

from modules.office.tex import BIG, NAMES, Parser

nsmap.setdefault("m", "http://schemas.openxmlformats.org/officeDocument/2006/math")


def _el(name: str, *children):
    e = OxmlElement(f"m:{name}")
    for c in children:
        e.append(c)
    return e


def _run(text: str):
    t = _el("t")
    t.text = text
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    return _el("r", t)


def _draw(x: tuple) -> list:
    kind = x[0]
    if kind == "t":
        return [_run(x[1])] if x[1] else []
    if kind == "row":
        return [y for c in x[1] for y in _draw(c)]

    def box(name: str, row: list | None):
        return _el(name, *[y for c in row or [] for y in _draw(c)])
    if kind == "frac":
        return [_el("f", box("num", x[1]), box("den", x[2]))]
    if kind == "sqrt":
        props = _el("radPr")
        if x[2] is None:
            hide = _el("degHide")
            hide.set(qn("m:val"), "1")
            props.append(hide)
        return [_el("rad", props, box("deg", x[2]), box("e", x[1]))]
    _k, a, up, down = x
    if a[0] == "t" and a[1] and a[1] in BIG:
        chr_ = _el("chr")
        chr_.set(qn("m:val"), a[1])
        return [_el("nary", _el("naryPr", chr_), box("sub", down), box("sup", up), _el("e"))]
    if up and down:
        return [_el("sSubSup", box("e", [a]), box("sub", down), box("sup", up))]
    return [_el("sSub", box("e", [a]), box("sub", down)) if down else _el("sSup", box("e", [a]), box("sup", up))]


def to_omml(src: str):
    return _el("oMath", *_draw(("row", Parser(src).row(""))))


def from_omml(e) -> str:
    """Formula of a Word file → LaTeX; what the language does not know is kept as its text."""
    def kids(x) -> str:
        return "".join(one(c) for c in x) if x is not None else ""

    def part(x, name: str) -> str:
        return kids(x.find(qn(f"m:{name}"))).strip()

    def one(x) -> str:
        tag = x.tag.rsplit("}", 1)[-1] if isinstance(x.tag, str) else ""
        if tag == "r":
            text = "".join(t.text or "" for t in x.findall(qn("m:t")))
            if re.fullmatch(r"[^\W\d_]{2,}", text) and text not in NAMES:
                return f"\\text{{{text}}}"
            return "".join(f"\\{NAMES[c]} " if c in NAMES else f"\\{c}" if c in "{}_^#%&$" else c for c in text)
        if tag == "f":
            return f"\\frac{{{part(x, 'num')}}}{{{part(x, 'den')}}}"
        if tag == "rad":
            deg = part(x, "deg")
            return f"\\sqrt{f'[{deg}]' if deg else ''}{{{part(x, 'e')}}}"
        if tag in ("sSup", "sSub", "sSubSup", "nary"):
            base = f"{{{part(x, 'e')}}}"
            after = ""
            if tag == "nary":
                sign = x.find(f"{qn('m:naryPr')}/{qn('m:chr')}")
                base, after = f"\\{NAMES.get(sign.get(qn('m:val')) if sign is not None else '∫', 'int')}", part(x, "e")
            sub, sup = part(x, "sub"), part(x, "sup")
            low, high = f"_{{{sub}}}" if sub else "", f"^{{{sup}}}" if sup else ""
            return base + low + high + (f" {after}" if after else "")
        if tag == "d":
            return f"({part(x, 'e')})"
        return "" if tag.endswith("Pr") else kids(x)
    return re.sub(r"\{(\w)\}(?=[_^])", r"\1", kids(e)).strip()[:2000]
