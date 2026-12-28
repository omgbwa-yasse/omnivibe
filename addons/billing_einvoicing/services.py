"""E-invoicing of subscription invoices.

RG01 — each issued subscription invoice (billing.invoice_issued) gets one submission, attached to the issuer entity
       of the billing settings; without an issuer entity, nothing is sent (the operator must set it).
RG02 — the platform, the attempts and the seller tax number are those of tax_einvoicing for that entity
       (one configuration for all the invoices of the entity).
RG03 — accepted: id and QR kept; rejected: the reason, and `send` again after correction.
"""
from __future__ import annotations

from omni.sector import RuleError, emit, transition

from .models import Submission

S = Submission.State


def build(inv) -> dict:
    from addons.tax_einvoicing.services import _setting
    lines = [{"label": ln.description, "qty": str(ln.quantity), "price": str(ln.unit_price), "vat": str(inv.tax_rate),
              "subtotal": str(ln.amount)} for ln in inv.lines.all().order_by("pk")]
    if not inv.number or not lines or any(not x["label"].strip() for x in lines):
        raise RuleError("RG02", "The invoice needs a number and labelled lines.")
    acc = inv.account
    return {"seller_tax_id": "", "customer": acc.legal_name,
            "customer_tax_id": acc.tax_id, "kind": "invoice", "number": inv.number, "date": inv.issued_on.isoformat(),
            "currency": inv.currency, "lines": lines, "untaxed": str(inv.subtotal - inv.discount),
            "total": str(inv.total)}


def send(sub: Submission, *, actor=None, **_):
    from addons.tax_einvoicing.services import PROVIDERS, _setting
    if sub.state == S.ACCEPTED:
        raise RuleError("RG03", "This invoice is already certified.")
    if sub.attempts >= int(_setting(sub.entity_id, "max_attempts", 5)):
        raise RuleError("RG03", "Too many attempts.")
    sub.attempts += 1
    try:
        sub.payload = build(sub.invoice)
        sub.payload["seller_tax_id"] = str(_setting(sub.entity_id, "seller_tax_id", ""))
    except RuleError as e:
        sub.state, sub.error = S.REJECTED, str(e)[:500]
        sub.save()
        return sub
    fn = PROVIDERS.get(_setting(sub.entity_id, "provider", "demo"))
    if fn is None:
        raise RuleError("RG02", "Unknown e-invoicing provider.")
    answer = fn(sub, sub.payload)
    if answer.get("accepted"):
        transition(sub, S.ACCEPTED, allowed=(S.PENDING, S.REJECTED), action="send")
        sub.tax_uid, sub.qr, sub.error = answer.get("uid", ""), answer.get("qr", ""), ""
        emit("billing_einvoicing.accepted", sub, uid=sub.tax_uid)
    else:
        sub.state, sub.error = S.REJECTED, str(answer.get("reason") or "rejected")[:500]
    sub.save()
    return sub


def on_issued(event, payload):
    from modules.cloud_billing.models import BillingSettings, Invoice
    entity_id = BillingSettings.get().issuer_entity_id
    inv = Invoice.objects.filter(pk=payload.get("invoice_id")).first()
    if inv is None or not entity_id:
        return
    sub, created = Submission.objects.get_or_create(invoice=inv, defaults={"entity_id": entity_id})
    if created:
        send(sub)
