"""Import registry (module 123).

A module registers what can be imported into it, in AppConfig.ready():

    register(Importer(code="contacts", module="contacts", label=_("Contacts"), permission="contacts.add_contact",
                      fields=[Column("name", _("Name"), required=True, aliases=["nom"]), ...],
                      create=create_row))

`create(actor=…, entity_id=…, row={field: text}, context=dict)` creates one object through the module's
own services (rights, validation, audit) and returns a short label; it raises ValidationError on a bad row.
`context` is shared by the rows of one import (e.g. codes created earlier in the same file).
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Column:
    name: str
    label: Any                       # lazy translation
    required: bool = False
    aliases: tuple[str, ...] = ()    # header spellings recognised by the automatic mapping
    help: Any = ""


@dataclass(frozen=True)
class Importer:
    code: str
    module: str
    label: Any
    permission: str
    fields: list[Column]
    create: Callable[..., str]
    help: Any = ""
    example: list[dict[str, str]] = field(default_factory=list)


_importers: dict[str, Importer] = {}


def register(importer: Importer) -> None:
    _importers[importer.code] = importer


def get(code: str) -> Importer:
    try:
        return _importers[code]
    except KeyError:
        raise LookupError(code) from None


def all_importers() -> list[Importer]:
    return sorted(_importers.values(), key=lambda i: (i.module, i.code))


# ---- helpers for the `create` functions of the modules ------------------------------------------

def normalize(text: str) -> str:
    """'Raison sociale ' → 'raisonsociale' (case, accents, spaces and punctuation ignored)."""
    import unicodedata
    plain = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return "".join(c for c in plain.lower() if c.isalnum())


def choice(value: str, mapping: dict[str, str], *, default: str | None = None, field_name: str) -> str:
    """Map a spreadsheet word ('Organisation', 'société', 'company') to an enumeration value."""
    from django.core.exceptions import ValidationError
    from django.utils.translation import gettext as _
    if not value.strip():
        if default is not None:
            return default
        raise ValidationError({field_name: [_("This field is required.")]})
    key = normalize(value)
    for word, target in mapping.items():
        if normalize(word) == key:
            return target
    raise ValidationError({field_name: [_("Unknown value “%(value)s”.") % {"value": value}]})


def parse_date(value: str, *, field_name: str):
    """'29/11/2026', '2026-11-29' or an Excel date already converted to ISO → date; blank → None."""
    import datetime as dt

    from django.core.exceptions import ValidationError
    from django.utils.translation import gettext as _
    value = value.strip()
    if not value:
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return dt.datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    raise ValidationError({field_name: [_("Invalid date “%(value)s” (expected DD/MM/YYYY).") % {"value": value}]})
