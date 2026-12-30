"""Extension point of the editors: each editor add-on (Notes, Word, Excel, PowerPoint) registers one `Kind`.

The module itself only knows plain files. A kind says how to start an empty document, how to read its text (search,
comparison of versions) and which file formats it imports and exports. Importers and exporters receive a `Context`
to store and read the pictures of the document.
"""
from __future__ import annotations

import io
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Context:
    """Pictures of the document being converted. `add` returns the address to write in the content."""
    add: Callable[[bytes, str, str], str]            # (data, mime, name) → src
    read: Callable[[str], tuple[bytes, str] | None]  # src → (data, mime)


@dataclass
class Format:
    ext: str
    mime: str
    load: Callable[[bytes, Context], Any] | None = None           # file → content
    dump: Callable[[Any, Context, str], bytes] | None = None      # content, context, title → file


@dataclass
class Kind:
    code: str
    label: str                                       # French label, shown by the screens
    label_en: str
    addon: str
    blank: Callable[[], Any]
    to_text: Callable[[Any], str]
    formats: list[Format] = field(default_factory=list)
    validate: Callable[[Any], None] | None = None    # raises ValueError on an unusable content
    from_markdown: Callable[[str], Any] | None = None
    # (content, context, title, pages) → (PDF/A, characters that could not be drawn); `pages`: stop after so many
    pdf: Callable[[Any, Context, str, int | None], tuple[bytes, set[str]]] | None = None

    def __post_init__(self) -> None:
        if self.pdf:
            draw = self.pdf
            self.formats.append(Format("pdf", "application/pdf",
                                       dump=lambda content, ctx, title: draw(content, ctx, title, None)[0]))

    def importer(self, ext: str) -> Format | None:
        return next((f for f in self.formats if f.ext == ext and f.load), None)

    def exporter(self, ext: str) -> Format | None:
        return next((f for f in self.formats if f.ext == ext and f.dump), None)


def check_archive(data: bytes, limit: int = 300 * 1024 * 1024) -> None:
    """Office files are zip archives: refuse one that would fill the memory once opened."""
    if data[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(i.file_size for i in z.infolist()) > limit:
                raise ValueError("archive too large")


KINDS: dict[str, Kind] = {}


def register(kind: Kind) -> None:
    KINDS[kind.code] = kind


def enabled(entity_id: int) -> dict[str, Kind]:
    """Editors switched on for the entity (Marketplace)."""
    from omni.core.activation import is_enabled
    return {c: k for c, k in KINDS.items() if is_enabled(k.addon, entity_id)}


def for_extension(ext: str, entity_id: int) -> Kind | None:
    """The editor that opens a file; Word before Notes for a plain text."""
    found = [k for k in enabled(entity_id).values() if k.importer(ext)]
    return next((k for k in found if k.code != "note"), found[0] if found else None)
