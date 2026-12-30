"""Rich text shared by the Notes and Word editors: the JSON tree of the web editor (ProseMirror) read as plain text,
and converted from and to Markdown."""
from __future__ import annotations

import re

BLOCKS = {"paragraph", "heading", "blockquote", "codeBlock", "listItem", "taskItem", "tableRow", "horizontalRule"}


def node(kind: str, content: list | None = None, **attrs) -> dict:
    out: dict = {"type": kind}
    if attrs:
        out["attrs"] = attrs
    if content:
        out["content"] = content
    return out


def text_node(text: str, *marks: dict) -> dict:
    out: dict = {"type": "text", "text": text}
    if marks:
        out["marks"] = list(marks)
    return out


def blank() -> dict:
    return {"type": "doc", "content": [node("paragraph")]}


def validate(content) -> None:
    if not isinstance(content, dict) or content.get("type") != "doc" or not isinstance(content.get("content"), list):
        raise ValueError("Unexpected document content")


def inline_text(n: dict) -> str:
    if n.get("type") == "text":
        return n.get("text", "")
    if n.get("type") == "hardBreak":
        return "\n"
    attrs = n.get("attrs") or {}
    if n.get("type") in ("chip", "equation", "footnote"):
        return {"chip": f"{attrs.get('label') or ''}", "equation": f"{attrs.get('tex') or ''}",
                "footnote": f" ({attrs.get('note') or ''})"}[n["type"]]
    return "".join(inline_text(c) for c in n.get("content") or [])


def to_text(content) -> str:
    """One line per block; the cells of a table row are separated by tabs."""
    lines: list[str] = []

    def walk(n: dict) -> None:
        kind = n.get("type")
        if kind == "tableRow":
            lines.append("\t".join(" ".join(inline_text(p) for p in c.get("content") or [])
                                   for c in n.get("content") or []))
        elif kind in ("paragraph", "heading", "codeBlock"):
            lines.append(inline_text(n))
        else:
            for c in n.get("content") or []:
                walk(c)
    walk(content or {})
    return "\n".join(lines).strip()


def preview(content, limit: int = 12) -> dict:
    """First lines and first picture, for the board: [{"t": text, "done": true | false | None}]."""
    lines: list[dict] = []
    picture = ""

    def walk(n: dict, done: bool | None = None) -> None:
        nonlocal picture
        kind = n.get("type")
        if kind == "image" and not picture:
            picture = str((n.get("attrs") or {}).get("src") or "")
        if len(lines) >= limit and picture:
            return
        if kind == "taskItem":
            done = bool((n.get("attrs") or {}).get("checked"))
        if kind in ("paragraph", "heading", "codeBlock"):
            text = inline_text(n).strip()
            if text and len(lines) < limit:
                lines.append({"t": text[:300], "done": done})
        elif kind != "text":
            for c in n.get("content") or []:
                walk(c, done)
    walk(content or {})
    return {"lines": lines, "picture": picture}


# ── Markdown ──────────────────────────────────────────────────────────────────────────────────
_INLINE = re.compile(r"(\*\*(?P<b>.+?)\*\*|__(?P<b2>.+?)__|(?<![\w*])\*(?P<i>[^*\s][^*]*?)\*(?!\w)|~~(?P<s>.+?)~~"
                     r"|`(?P<c>[^`]+)`|\[(?P<t>[^\]]+)\]\((?P<u>https?://[^)\s]+|mailto:[^)\s]+)\))")


def _inline(text: str) -> list[dict]:
    out, pos = [], 0
    for m in _INLINE.finditer(text):
        if m.start() > pos:
            out.append(text_node(text[pos:m.start()]))
        g = m.groupdict()
        if g["b"] or g["b2"]:
            out.append(text_node(g["b"] or g["b2"], {"type": "bold"}))
        elif g["i"]:
            out.append(text_node(g["i"], {"type": "italic"}))
        elif g["s"]:
            out.append(text_node(g["s"], {"type": "strike"}))
        elif g["c"]:
            out.append(text_node(g["c"], {"type": "code"}))
        else:
            out.append(text_node(g["t"], {"type": "link", "attrs": {"href": g["u"]}}))
        pos = m.end()
    if pos < len(text):
        out.append(text_node(text[pos:]))
    return out


def _para(text: str) -> dict:
    return node("paragraph", _inline(text)) if text else node("paragraph")


_ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")
_TASK = re.compile(r"^\[([ xX])\]\s+(.*)$")


def _list(lines: list[str], start: int, indent: int) -> tuple[dict, int]:
    m = _ITEM.match(lines[start])
    task = bool(_TASK.match(m[3]))
    kind = "taskList" if task else "orderedList" if m[2][0].isdigit() else "bulletList"
    items, i = [], start
    while i < len(lines):
        m = _ITEM.match(lines[i])
        if not m or len(m[1].expandtabs(4)) < indent:
            break
        if len(m[1].expandtabs(4)) > indent:
            sub, i = _list(lines, i, len(m[1].expandtabs(4)))
            items[-1]["content"].append(sub)
            continue
        is_task = _TASK.match(m[3])
        this = "taskList" if is_task else "orderedList" if m[2][0].isdigit() else "bulletList"
        if this != kind:
            break
        if is_task:
            items.append(node("taskItem", [_para(is_task[2])], checked=is_task[1] in "xX"))
        else:
            items.append(node("listItem", [_para(m[3])]))
        i += 1
    return node(kind, items), i


def from_markdown(text: str) -> dict:
    lines, out, i = text.replace("\r\n", "\n").split("\n"), [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.lstrip().startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].lstrip().startswith("```"):
                j += 1
            code = "\n".join(lines[i + 1:j])
            out.append(node("codeBlock", [text_node(code)] if code else None))
            i = j + 1
        elif m := re.match(r"^(#{1,6})\s+(.*)$", line):
            out.append(node("heading", _inline(m[2].strip()), level=min(len(m[1]), 4)))
            i += 1
        elif re.match(r"^\s*([-*_])(\s*\1){2,}\s*$", line):
            out.append(node("horizontalRule"))
            i += 1
        elif line.startswith(">"):
            j = i
            while j < len(lines) and lines[j].startswith(">"):
                j += 1
            out.append(node("blockquote", from_markdown("\n".join(x[1:].lstrip() for x in lines[i:j]))["content"]))
            i = j
        elif _ITEM.match(line):
            lst, i = _list(lines, i, len(_ITEM.match(line)[1].expandtabs(4)))
            out.append(lst)
        elif line.lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?[\s:|-]+\|?\s*$", lines[i + 1]):
            rows, j = [], i
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                if j != i + 1:
                    rows.append([c.strip() for c in lines[j].strip().strip("|").split("|")])
                j += 1
            width = max(map(len, rows))
            out.append(node("table", [
                node("tableRow", [node("tableHeader" if r == 0 else "tableCell", [_para(c)])
                                  for c in cells + [""] * (width - len(cells))])
                for r, cells in enumerate(rows)]))
            i = j
        else:
            j = i
            while j < len(lines) and lines[j].strip() and not re.match(r"^(#{1,6}\s|>|```|\s*([-*+]|\d+[.)])\s|\|)",
                                                                       lines[j]):
                j += 1
            j = max(j, i + 1)
            out.append(_para(" ".join(x.strip() for x in lines[i:j])))
            i = j
    return {"type": "doc", "content": out or [node("paragraph")]}


def _md_inline(n: dict) -> str:
    if n.get("type") == "hardBreak":
        return "  \n"
    if n.get("type") == "image":
        return f"![{(n.get('attrs') or {}).get('alt') or ''}]({(n.get('attrs') or {}).get('src') or ''})"
    if n.get("type") in ("chip", "equation", "footnote"):
        return inline_text(n)
    if n.get("type") != "text":
        return "".join(_md_inline(c) for c in n.get("content") or [])
    t = n.get("text", "")
    for m in n.get("marks") or []:
        kind = m.get("type")
        if kind == "link":
            t = f"[{t}]({(m.get('attrs') or {}).get('href', '')})"
        elif kind in ("bold", "italic", "strike", "code"):
            w = {"bold": "**", "italic": "*", "strike": "~~", "code": "`"}[kind]
            t = f"{w}{t}{w}"
    return t


def to_markdown(content) -> str:
    def block(n: dict, depth: int = 0) -> list[str]:
        kind, kids, attrs = n.get("type"), n.get("content") or [], n.get("attrs") or {}
        if kind == "heading":
            return ["#" * int(attrs.get("level") or 1) + " " + _md_inline(n), ""]
        if kind == "paragraph":
            return [_md_inline(n), ""]
        if kind == "image":
            return [_md_inline(n), ""]
        if kind == "codeBlock":
            return ["```", inline_text(n), "```", ""]
        if kind == "horizontalRule":
            return ["---", ""]
        if kind == "blockquote":
            return ["> " + x if x else ">" for k in kids for x in block(k)][:-1] + [""]
        if kind in ("bulletList", "orderedList", "taskList"):
            out = []
            for i, item in enumerate(kids):
                mark = f"{i + 1}." if kind == "orderedList" else "-"
                if kind == "taskList":
                    mark += " [x]" if (item.get("attrs") or {}).get("checked") else " [ ]"
                first, *rest = item.get("content") or [node("paragraph")]
                out.append("  " * depth + f"{mark} {_md_inline(first)}")
                for r in rest:
                    out += [x for x in block(r, depth + 1) if x]
            return out + ([""] if depth == 0 else [])
        if kind == "table":
            rows = [[" ".join(_md_inline(p) for p in c.get("content") or []).replace("|", "\\|")
                     for c in r.get("content") or []] for r in kids]
            if not rows:
                return []
            return ["| " + " | ".join(rows[0]) + " |", "|" + " --- |" * len(rows[0]),
                    *["| " + " | ".join(r) + " |" for r in rows[1:]], ""]
        return [x for k in kids for x in block(k, depth)]
    return "\n".join(x for k in (content or {}).get("content") or [] for x in block(k)).strip() + "\n"


def from_plain(text: str) -> dict:
    """Plain text: one paragraph per line, nothing interpreted."""
    lines = text.replace("\r\n", "\n").rstrip("\n").split("\n")
    return {"type": "doc", "content": [node("paragraph", [text_node(x)]) if x else node("paragraph") for x in lines]}
