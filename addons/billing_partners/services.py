"""Reseller partners.

RG01 — a customer account belongs to one partner at most.
RG02 — when an invoice of a brought account is paid (billing.invoice_paid), the partner earns its commission % of
       the amount excluding tax (subtotal − discount), during the first `months` months of the account (0 = always);
       once per invoice.
RG03 — a statement gathers the commissions not yet on a statement; paid, it is frozen.
"""
from __future__ import annotations

import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from omni.sector import RuleError, emit, transition

from .models import Commission, PartnerAccount, Statement


def _months_between(a: dt.date, b: dt.date) -> int:
    return (b.year - a.year) * 12 + b.month - a.month


def on_paid(event, payload):
    from modules.cloud_billing.models import Invoice
    inv = Invoice.objects.filter(pk=payload.get("invoice_id")).first()
    if inv is None or Commission.objects.filter(invoice=inv).exists():
        return
    link = PartnerAccount.objects.filter(account_id=inv.account_id).select_related("partner").first()
    if link is None or not link.partner.is_active:
        return
    p = link.partner
    if p.months and _months_between(link.since, inv.period_start) >= p.months:
        return
    base = Decimal(inv.subtotal) - Decimal(inv.discount)
    amount = (base * Decimal(p.commission_percent) / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    c = Commission.objects.create(entity_id=p.entity_id, partner=p, invoice=inv, base=base, amount=amount)
    emit("billing_partners.earned", c, amount=str(amount))


def gather(st: Statement, *, actor=None, **_):
    if st.state != Statement.State.DRAFT:
        raise RuleError("RG03", "A paid statement is not changed.")
    Commission.objects.filter(partner=st.partner, statement__isnull=True).update(statement=st)
    st.total = sum((c.amount for c in st.commissions.all()), Decimal(0))
    st.save()
    return st


def pay(st: Statement, *, actor=None, reference: str = "", **_):
    gather(st)
    if not st.total:
        raise RuleError("RG03", "Nothing to pay on this statement.")
    transition(st, Statement.State.PAID, allowed=(Statement.State.DRAFT,), action="pay")
    st.reference = reference or st.reference
    st.save()
    return st
