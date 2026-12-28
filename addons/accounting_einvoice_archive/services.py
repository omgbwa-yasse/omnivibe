"""Evidential archive of issued invoices.

RG01 — every posted invoice or credit note is sealed once, when it is posted (event invoice.posted /
       credit_note.posted): canonical content (number, date, customer, lines, totals), SHA-256 of that content
       chained with the previous seal of the entity — removing or changing one breaks the chain.
RG02 — a sealed invoice is never changed nor deleted while it is kept (P01, 10 years by default).
RG03 — `verify` recomputes every seal of the entity in order; a broken link is reported with its sequence.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json

from django.db import transaction
from django.db.models.signals import pre_delete
from django.dispatch import receiver
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import RuleError

from .models import Sealed


def _years(entity_id) -> int:
    try:
        return int(get_setting("accounting_einvoice_archive", "retention_years", entity=entity_id) or 10)
    except Exception:  # noqa: BLE001
        return 10


def canonical(doc) -> dict:
    return {"kind": doc.kind, "number": doc.number, "date": doc.date.isoformat(),
            "customer": getattr(doc.customer, "name", "") if doc.customer_id else "",
            "lines": [{"label": ln.label, "quantity": str(ln.quantity), "unit_price": str(ln.unit_price),
                       "tax_rate": str(getattr(ln, "tax_rate", "")), "subtotal": str(ln.subtotal)}
                      for ln in doc.lines.all().order_by("pk")],
            "untaxed": str(getattr(doc, "untaxed", "")), "total": str(doc.total), "currency": getattr(doc, "currency", "")}


def seal_of(content: dict, previous: str) -> str:
    raw = json.dumps(content, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "|" + previous
    return hashlib.sha256(raw.encode()).hexdigest()


@transaction.atomic
def seal(doc) -> Sealed:
    existing = Sealed.objects.filter(document=doc).first()
    if existing:
        return existing
    last = Sealed.objects.select_for_update().filter(entity_id=doc.entity_id).order_by("-sequence").first()
    content = canonical(doc)
    prev = last.sha256 if last else ""
    y = _years(doc.entity_id)
    d = doc.date
    return Sealed.objects.create(entity_id=doc.entity_id, document=doc, sequence=(last.sequence + 1) if last else 1,
                                 content=content, previous=prev, sha256=seal_of(content, prev),
                                 retain_until=dt.date(d.year + y, d.month, min(d.day, 28)))


def on_posted(event, payload):
    from modules.sales.models import SalesDocument
    doc = SalesDocument.objects.filter(pk=payload.get("id")).first()
    if doc is not None and doc.number:
        seal(doc)


def verify(entity_id: int) -> dict:
    prev, broken, n = "", [], 0
    now = timezone.now()
    for s in Sealed.objects.filter(entity_id=entity_id).order_by("sequence"):
        n += 1
        ok = s.previous == prev and s.sha256 == seal_of(s.content, s.previous)
        current = canonical(s.document)
        ok = ok and current == s.content
        if not ok:
            broken.append(s.sequence)
        Sealed.objects.filter(pk=s.pk).update(verified_at=now, verified_ok=ok)
        prev = s.sha256
    return {"checked": n, "intact": not broken, "broken": broken}


def check(s: Sealed, *, actor=None, **_):
    verify(s.entity_id)
    s.refresh_from_db()
    return s


@receiver(pre_delete, sender=Sealed)
def _keep(sender, instance: Sealed, **_):
    if instance.retain_until >= timezone.localdate():
        raise RuleError("RG02", "A sealed invoice is kept until its retention date.")
