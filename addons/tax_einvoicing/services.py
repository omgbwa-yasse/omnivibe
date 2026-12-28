"""Certified e-invoicing.

RG01 — a posted invoice (or credit note) gets one submission, created when it is posted (P01 auto, default on).
RG02 — the data sent: seller tax number (entity), customer, number, date, lines (label, qty, price, VAT rate), totals;
       a line without label or an invoice without number is rejected before sending.
RG03 — the provider (P02) answers accepted (id + QR) or rejected (reason). `demo` accepts every valid invoice and
       builds a local id: it is for trials only, never a real certification. A rejected or failed submission is
       sent again after correction (`send`), at most P03 attempts (5).
"""
from __future__ import annotations

import hashlib

from omni.core.settings import get_setting
from omni.sector import RuleError, emit, transition

from .models import Submission

S = Submission.State
PROVIDERS = {}


def provider(name):
    def deco(fn):
        PROVIDERS[name] = fn
        return fn
    return deco


@provider("demo")
def _demo(sub: Submission, payload: dict) -> dict:
    digest = hashlib.sha256(repr(sorted(payload.items())).encode()).hexdigest()[:16].upper()
    uid = f"DEMO-{payload['seller_tax_id'] or 'X'}-{digest}"
    return {"accepted": True, "uid": uid, "qr": f"https://verify.invalid/{uid}"}


def _setting(entity_id, key, default):
    try:
        v = get_setting("tax_einvoicing", key, entity=entity_id)
    except Exception:  # noqa: BLE001
        v = None
    return default if v in (None, "") else v


def build(doc) -> dict:
    if not doc.number:
        raise RuleError("RG02", "The invoice has no number.")
    lines = []
    for ln in doc.lines.all().order_by("pk"):
        if not ln.label.strip():
            raise RuleError("RG02", "Every line needs a label.")
        lines.append({"label": ln.label, "qty": str(ln.quantity), "price": str(ln.unit_price),
                      "vat": str(ln.tax_rate), "subtotal": str(ln.subtotal)})
    entity = doc.entity
    tax_id = str(_setting(doc.entity_id, "seller_tax_id", ""))
    return {"seller": entity.name, "seller_tax_id": tax_id,
            "customer": getattr(doc.customer, "name", "") if doc.customer_id else "", "kind": doc.kind,
            "number": doc.number, "date": doc.date.isoformat(), "currency": doc.currency, "lines": lines,
            "untaxed": str(doc.untaxed), "total": str(doc.total)}


def send(sub: Submission, *, actor=None, **_):
    if sub.state == S.ACCEPTED:
        raise RuleError("RG03", "This invoice is already certified.")
    if sub.attempts >= int(_setting(sub.entity_id, "max_attempts", 5)):
        raise RuleError("RG03", "Too many attempts: contact the tax administration.")
    sub.attempts += 1
    try:
        sub.payload = build(sub.document)
    except RuleError as e:
        sub.state, sub.error = S.REJECTED, str(e)[:500]
        sub.save()
        return sub
    fn = PROVIDERS.get(_setting(sub.entity_id, "provider", "demo"))
    if fn is None:
        raise RuleError("RG03", "Unknown e-invoicing provider.")
    answer = fn(sub, sub.payload)
    if answer.get("accepted"):
        transition(sub, S.ACCEPTED, allowed=(S.PENDING, S.REJECTED, S.SENT), action="send")
        sub.tax_uid, sub.qr, sub.error = answer.get("uid", ""), answer.get("qr", ""), ""
        sub.save()
        emit("tax_einvoicing.accepted", sub, uid=sub.tax_uid)
    else:
        sub.state, sub.error = S.REJECTED, str(answer.get("reason") or "rejected")[:500]
        sub.save()
        emit("tax_einvoicing.rejected", sub, reason=sub.error)
    return sub


def on_posted(event, payload):
    from modules.sales.models import SalesDocument
    doc = SalesDocument.objects.filter(pk=payload.get("id")).first()
    if doc is None or not bool(_setting(doc.entity_id, "auto", True)):
        return
    sub, created = Submission.objects.get_or_create(document=doc, defaults={"entity_id": doc.entity_id})
    if created:
        send(sub)
