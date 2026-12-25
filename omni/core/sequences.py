"""Numbering sequences (omni-module-builder §3.3, §8 "Séquences").

A pattern such as ``CE-{ENTITY}-{YYYY}-{SEQ:5}`` is rendered with a counter per entity and period.
The number is taken in the caller's transaction with a row lock: no gap, no duplicate, even under
concurrent requests; a rolled-back transaction gives its number back.
"""
from __future__ import annotations

import datetime as dt
import re

from django.db import transaction
from django.utils.translation import gettext as _

from .models import Entity, SequenceCounter

TOKEN = re.compile(r"\{([A-Z]+)(?::(\d+))?\}")
TOKENS = {"ENTITY", "UNIT", "YYYY", "YY", "MM", "SEQ", "TYPE"}
MAX_LENGTH = 40


def validate_pattern(pattern: str, *, required: tuple[str, ...] = ("SEQ",)) -> None:
    """Raise ValueError with a readable message when the pattern cannot produce valid numbers."""
    if not pattern:
        raise ValueError(_("Enter a numbering format."))
    if "{" in TOKEN.sub("", pattern) or "}" in TOKEN.sub("", pattern):
        raise ValueError(_("Unbalanced braces in the format."))
    names = [m.group(1) for m in TOKEN.finditer(pattern)]
    unknown = sorted(set(names) - TOKENS)
    if unknown:
        raise ValueError(_("Unknown token(s): %(t)s.") % {"t": ", ".join("{" + u + "}" for u in unknown)})
    for token in required or ("SEQ",):
        if token.strip("{}").split(":")[0] not in names:
            raise ValueError(_("The format must contain {%(t)s}.") % {"t": token.strip("{}")})
    if names.count("SEQ") != 1:
        raise ValueError(_("The format must contain {SEQ} exactly once."))
    if len(render(pattern, entity_code="X" * 6, on=dt.date(2099, 12, 31), seq=999_999, unit="X" * 6,
                  type_code="X" * 6)) > MAX_LENGTH:
        raise ValueError(_("The numbers would be longer than %(n)s characters.") % {"n": MAX_LENGTH})


def period_of(reset: str, on: dt.date) -> str:
    return {"yearly": f"{on:%Y}", "monthly": f"{on:%Y-%m}"}.get(reset, "")


def render(pattern: str, *, entity_code: str, on: dt.date, seq: int, unit: str = "", type_code: str = "") -> str:
    def token(m: re.Match) -> str:
        name, width = m.group(1), m.group(2)
        if name == "SEQ":
            return f"{seq:0{int(width or 1)}d}"
        return {"ENTITY": entity_code, "UNIT": unit, "YYYY": f"{on:%Y}", "YY": f"{on:%y}", "MM": f"{on:%m}",
                "TYPE": type_code}[name]
    return TOKEN.sub(token, pattern)


def entity_code(entity: Entity) -> str:
    return entity.code or str(entity.pk)


def next_number(*, name: str, pattern: str, entity: Entity, on: dt.date, reset: str = "yearly",
                unit: str = "", type_code: str = "") -> str:
    """Take the next number (must run inside the transaction that saves the numbered object)."""
    if not transaction.get_connection().in_atomic_block:
        raise RuntimeError("next_number() must run inside transaction.atomic()")
    counter, _created = SequenceCounter.objects.select_for_update().get_or_create(
        entity=entity, name=name, period=period_of(reset, on))
    counter.last += 1
    counter.save(update_fields=["last"])
    return render(pattern, entity_code=entity_code(entity), on=on, seq=counter.last, unit=unit, type_code=type_code)


def preview(*, name: str, pattern: str, entity: Entity, on: dt.date, reset: str = "yearly",
            unit: str = "", type_code: str = "") -> str:
    """Next number that would be given today (nothing is reserved)."""
    last = SequenceCounter.objects.filter(entity=entity, name=name, period=period_of(reset, on)).values_list(
        "last", flat=True).first() or 0
    return render(pattern, entity_code=entity_code(entity), on=on, seq=last + 1, unit=unit, type_code=type_code)
