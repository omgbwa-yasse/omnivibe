"""Sheet of an application for the marketplace: what it is for, its features, its user guide and its history.

Everything is read from the documents delivered with the application, so the sheet follows them:
README.md, docs/01-cadrage.md, docs/SPEC.md (presentation, users), the « Fonctionnalité » tables of the
specification, docs/utilisateur.md (guide) and CHANGELOG.md (history).
"""
from __future__ import annotations

import re
from functools import cache
from pathlib import Path

from django.conf import settings

from .app_descriptions import DESCRIPTIONS, FEATURES

# Rows of a feature table that are not delivered with the application itself.
NOT_DELIVERED = re.compile(r"^(pourrait|ne fera pas|add-on|plus tard|exclu|hors p|v[1-9]\b)", re.I)
# Lines of a history that only concern the developers.
INTERNAL = re.compile(r"^(tests?|migrations?|docs?/|démo|documentation)\b", re.I)
ITEM = re.compile(r"^(\s*)([-*]|\d+[.)])\s+(.*)$")


def _plain(text: str) -> str:
    """Markdown → plain text: links keep their label, emphasis and code marks go."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\*\*|__(?=\S)|(?<=\S)__|`", "", text)
    text = re.sub(r"(?<![\w*])\*(?=\S)([^*]+?)(?<=\S)\*(?![\w*])", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def _capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def _tidy(text: str) -> str:
    """Drops what only concerns the installer or the developer: set-up notes, document paths, parameter codes."""
    text = re.split(r"\s(?:Installation|Spécification|Docs|Commande(?: quotidienne)?)\s?:?\s(?=[:`a-z_]*[_:/.a-z])", text)[0]
    text = re.sub(r"\s*\((?:RG|P)\d+\)", "", text)
    text = re.sub(r"\s+Dépend de [^.]*\.$", "", text.strip())
    return _capital(text.strip())


def _folder(name: str) -> Path | None:
    path = getattr(settings.OMNI_GRAPH.manifests[name], "path", None)
    return Path(path).parent if path else None


def _read(name: str, file: str) -> str:
    folder = _folder(name)
    path = folder / file if folder else None
    if not path or not path.is_file():
        return ""
    text = path.read_text(encoding="utf-8")
    return text if "\n" in text.strip() else text.replace("\\n", "\n")


def _blocks(text: str) -> list[dict]:
    """Paragraphs and lists of a Markdown extract; tables and code are left out."""
    out: list[dict] = []
    para: list[str] = []
    items: list[str] | None = None
    ordered = code = False

    def close():
        nonlocal para, items
        if para:
            out.append({"kind": "p", "text": _plain(" ".join(para))})
        if items:
            out.append({"kind": "steps" if ordered else "list", "items": [_plain(i) for i in items]})
        para, items = [], None

    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("```"):
            close()
            code = not code
            continue
        if code or line.startswith("|"):
            continue
        hit = ITEM.match(raw)
        if hit:
            if para:
                close()
            if not items:
                ordered = hit.group(2)[0].isdigit()
            items = [*(items or []), hit.group(3)]
        elif not line:
            if para:
                close()
        elif line.startswith("#"):
            close()
            out.append({"kind": "h", "text": _plain(line.lstrip("#"))})
        elif items and raw[:1] in " \t":
            items[-1] += " " + line                       # wrapped list item
        else:
            if items:
                close()
            para.append(line.lstrip("> "))
    close()
    return [b for b in out if b.get("text") or b.get("items")]


def _sections(text: str, level: str = "##") -> list[tuple[str, str]]:
    parts = re.split(rf"^{level}\s+(.+)$", text, flags=re.M)
    return [(_plain(parts[i]), parts[i + 1]) for i in range(1, len(parts) - 1, 2)]


def _section_text(text: str, title: str) -> str:
    body = next((b for t, b in _sections(text) if t.lower() == title), "")
    return next((b["text"] for b in _blocks(body) if b["kind"] == "p"), "")


@cache
def description(name: str) -> str:
    """Full presentation of the application."""
    if name in DESCRIPTIONS:
        return DESCRIPTIONS[name]
    for block in _blocks(_read(name, "README.md")):
        # « Parent : … » is the header line of the add-on READMEs; some then say « Ce qu'il fait : … » in a list.
        if block["kind"] == "p" and not re.match(r"(Module p|P)arents? :", block["text"]):
            return _tidy(block["text"])
        if block["kind"] == "list" and (what := next((i for i in block["items"] if i.startswith("Ce qu'il fait :")), "")):
            return _tidy(what.split(":", 1)[1])
    return (_section_text(_read(name, "docs/01-cadrage.md"), "objectif")
            or _section_text(_read(name, "docs/SPEC.md"), "rôle"))


def users(name: str) -> str:
    return _section_text(_read(name, "docs/01-cadrage.md"), "utilisateurs")


@cache
def features(name: str) -> list[str]:
    """Delivered features: the rows of the specification tables that have a « Fonctionnalité » column."""
    if name in FEATURES:
        return FEATURES[name]
    for file in ("docs/02-fonctionnalites.md", "docs/SPEC.md", "docs/01-cadrage.md"):
        out: list[str] = []
        column = None
        for line in _read(name, file).splitlines():
            if not line.strip().startswith("|"):
                column = None
                continue
            cells = [_plain(c) for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
            if column is None:
                column = next((i for i, c in enumerate(cells) if c.lower() in ("fonctionnalité", "fonctionnalités")), -1)
                continue
            if column < 0 or len(cells) <= column or not re.match(r"F\d", cells[0]):
                continue
            if any(NOT_DELIVERED.match(c) for c in cells[column + 1:]):
                continue
            if cells[column] and cells[column] not in out:
                out.append(cells[column])
        # Older specifications draw a tree: « ├── F01 Créer une tâche      A01 ».
        out = out or [m.group(1).strip() for m in re.finditer(r"^[├└]── F\d+ (.+?)(?:\s{2,}.*)?$", _read(name, file), re.M)
                      if "add-on" not in m.group(0)]
        if out:
            return out
    return []


def contents(name: str) -> list[dict]:
    """Lists the application manages, by heading, as its own screens name them."""
    from .vertical import REGISTRY, VReference
    from .vertical_i18n import label_fr

    groups: dict[str, list[str]] = {}
    for r in REGISTRY.get(name, []):
        label = _capital(label_fr(str(r.label or r.model._meta.verbose_name_plural)))
        heading = str(r.group) if r.group else ("Configuration" if issubclass(r.model, VReference) else "")
        heading = "Configuration" if heading == "Paramétrage" else heading
        if label not in groups.setdefault(heading, []):
            groups[heading].append(label)
    return [{"title": t, "items": i} for t, i in sorted(groups.items(), key=lambda g: g[0] == "Configuration")]


@cache
def guide(name: str) -> list[dict]:
    text = _read(name, "docs/utilisateur.md")
    return [{"title": t, "blocks": b} for t, body in _sections(text) if (b := _blocks(body))]


@cache
def changelog(name: str) -> list[dict]:
    """Versions of the application, latest first: {version, date (ISO or ""), changes: [{title, items}]}."""
    out = []
    for title, body in _sections(_read(name, "CHANGELOG.md")):
        date = re.search(r"\d{4}-\d{2}-\d{2}", title)
        version = re.search(r"\d+\.\d+(?:\.\d+)?", title.replace(date.group(), "") if date else title)
        changes: list[dict] = []
        heading = ""
        for block in _blocks(body):
            if block["kind"] == "h":
                heading = block["text"]
                continue
            items = [i for i in block.get("items") or [block["text"]] if not INTERNAL.match(i)]
            if not items or INTERNAL.match(heading):
                continue
            if changes and changes[-1]["title"] == heading:
                changes[-1]["items"] += items
            else:
                changes.append({"title": heading, "items": list(items)})
        if changes and all(changes != seen["changes"] for seen in out):
            out.append({"version": version.group() if version else "", "date": date.group() if date else "",
                        "changes": changes})
    return out


def sheet(name: str) -> dict:
    manifest = settings.OMNI_GRAPH.manifests[name]
    return {
        "description": description(name),
        "users": users(name),
        "features": features(name),
        "contents": contents(name),
        "guide": guide(name),
        "settings": [str(s["label"]) for s in manifest.settings if s.get("label")],
        "changelog": changelog(name),
    }
