"""Withholding taxes.

RG01 — amount = base × rate, rounded to the unit (XAF); below the minimum base of the rate, nothing is withheld
       (refused: record the payment without withholding).
RG02 — `withhold` numbers the certificate (RAS-YYYY-NNNN) and, when the accounting module is installed, posts
       Dr 401 supplier / Cr tax account (journal OD) — the payment to the supplier is then net of the tax.
RG03 — the monthly return gathers the withheld items of the month not yet declared; filed, its items are frozen;
       a withheld item of a filed month cannot be cancelled.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from django.apps import apps

from omni.sector import RuleError, assign_number, emit, transition

from .models import Declaration, Withholding

W = Withholding.State


def compute(w: Withholding) -> Decimal:
    return (Decimal(w.base) * Decimal(w.rate.percent) / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def withhold(w: Withholding, *, actor=None, **_):
    if w.base <= 0 or w.base < w.rate.threshold:
        raise RuleError("RG01", "The base is below the minimum base of this rate.", "base")
    w.amount = compute(w)
    transition(w, W.WITHHELD, allowed=(W.DRAFT,), action="withhold")
    assign_number(w, name="tax_withholding.certificate", pattern="RAS-{YYYY}-{SEQ:4}")
    w.save()
    if apps.is_installed("modules.accounting"):
        from modules.accounting.services import LineIn, post_entry
        try:
            post_entry(actor=None, entity_id=w.entity_id, journal_code="OD", date=w.date,
                       label=f"Retenue {w.rate.code} {w.supplier}", source="tax_withholding", source_ref=str(w.pk),
                       lines=[LineIn("401", debit=w.amount, partner_name=w.supplier),
                              LineIn(w.rate.account, credit=w.amount)])
        except Exception as e:  # noqa: BLE001 — books not ready: the certificate stays, the posting is reported
            emit("tax_withholding.posting_failed", w, error=str(e)[:200])
    emit("tax_withholding.withheld", w, amount=str(w.amount))
    return w


def cancel(w: Withholding, *, actor=None, **_):
    if w.declaration_id and w.declaration.state != Declaration.State.DRAFT:
        raise RuleError("RG03", "This withholding is in a filed return.")
    transition(w, W.CANCELLED, allowed=(W.DRAFT, W.WITHHELD), action="cancel")
    w.declaration = None
    w.save()
    return w


def gather(d: Declaration, *, actor=None, **_):
    if d.state != Declaration.State.DRAFT:
        raise RuleError("RG03", "A filed return is not changed.")
    qs = Withholding.objects.filter(entity_id=d.entity_id, state__in=(W.WITHHELD, W.DECLARED),
                                    date__year=d.year, date__month=d.month)
    qs.filter(declaration__isnull=True).update(declaration=d)
    items = list(Withholding.objects.filter(declaration=d).exclude(state=W.CANCELLED))
    d.total, d.count = sum((i.amount for i in items), Decimal(0)), len(items)
    d.save()
    return d


def file(d: Declaration, *, actor=None, reference: str = "", **_):
    gather(d)
    if not d.count:
        raise RuleError("RG03", "Nothing to declare this month.")
    transition(d, Declaration.State.FILED, allowed=(Declaration.State.DRAFT,), action="file")
    d.reference = reference or d.reference
    d.save()
    Withholding.objects.filter(declaration=d, state=W.WITHHELD).update(state=W.DECLARED)
    return d


def pay(d: Declaration, *, actor=None, **_):
    transition(d, Declaration.State.PAID, allowed=(Declaration.State.FILED,), action="pay")
    d.save()
    return d
