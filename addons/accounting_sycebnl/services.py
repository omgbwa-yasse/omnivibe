"""RG01 a grant is used only while active and within its dates, never beyond what was received (P01);
RG02 received / used are kept up to date; RG03 carried-forward restricted funds = received − used − refunded
at the closing date; RG04 closing needs the whole grant used or refunded (P02); RG05 SMT book: cash and bank
cannot go negative (P03), numbered per year; RG06 SMT statements (receipts and payments, cash position);
RG07 statements of resources and uses of the entity from its ledger (SYCEBNL headings)."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import assign_number, require

from .models import CashEntry, Grant, GrantMovement

M = "accounting_sycebnl"
ZERO = Decimal("0")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def _sum(qs) -> Decimal:
    return qs.aggregate(s=Sum("amount"))["s"] or ZERO


def refresh(grant: Grant) -> None:
    mv = grant.movements
    received = _sum(mv.filter(kind="receipt"))
    used = _sum(mv.filter(kind="use"))
    Grant.objects.filter(pk=grant.pk).update(received=received, used=used)
    grant.received, grant.used = received, used


def validate_movement(m: GrantMovement) -> None:
    g = m.grant
    require(g.status == "active", "RG01", _("The grant is not in use."), "grant")
    if m.kind == "use":
        require(g.start <= m.date <= g.end, "RG01", _("The expense is outside the grant period."), "date")
        if not _p("grant.allow_advance", m.entity_id):
            mv = g.movements.exclude(pk=m.pk)
            left = _sum(mv.filter(kind="receipt")) - _sum(mv.filter(kind__in=["use", "refund"]))
            require(m.amount <= left, "RG01", _("More than the funds received: ") + str(left), "amount")
    if m.kind == "receipt":
        require(
            _sum(g.movements.filter(kind="receipt").exclude(pk=m.pk)) + m.amount <= g.amount,
            "RG01",
            _("More than the amount granted."),
            "amount",
        )


def after_movement(m: GrantMovement) -> None:
    refresh(m.grant)


def carried_forward(grant: Grant, on: dt.date | None = None) -> Decimal:
    """RG03 restricted funds still to be used at a date."""
    mv = grant.movements.filter(date__lte=on) if on else grant.movements
    return _sum(mv.filter(kind="receipt")) - _sum(mv.filter(kind__in=["use", "refund"]))


def guard_close(g: Grant, actor, data) -> None:
    left = carried_forward(g)
    require(
        left == ZERO or not _p("grant.close_requires_zero", g.entity_id),
        "RG04",
        _("Funds remain to be used or refunded: ") + str(left),
    )


def grant_report(g: Grant, actor=None, data=None) -> dict:
    """R01 use of the grant for the funder: by budget line, with the balance carried forward."""
    lines = g.movements.filter(kind="use").values("budget_line").annotate(total=Sum("amount")).order_by("budget_line")
    return {
        "grant": str(g),
        "donor": str(g.donor),
        "granted": str(g.amount),
        "received": str(g.received),
        "used": str(g.used),
        "refunded": str(_sum(g.movements.filter(kind="refund"))),
        "carried_forward": str(carried_forward(g)),
        "rate": str((g.used / g.amount * 100).quantize(Decimal("0.1")) if g.amount else ZERO),
        "by_line": [{"line": r["budget_line"] or "—", "total": str(r["total"])} for r in lines],
    }


def dedicated_funds(*, entity_id: int, on: dt.date) -> dict:
    """R02 table of restricted funds (« fonds dédiés ») at the closing date, for the notes."""
    rows = []
    for g in Grant.objects.filter(entity_id=entity_id, start__lte=on).exclude(status="draft").select_related("donor"):
        left = carried_forward(g, on)
        rows.append({"grant": str(g), "donor": str(g.donor), "granted": str(g.amount), "carried_forward": str(left)})
    return {
        "date": on.isoformat(),
        "rows": rows,
        "total": str(sum((Decimal(r["carried_forward"]) for r in rows), ZERO)),
    }


# ── Minimal cash system (SMT) ────────────────────────────────────────────────────────────────


def _position(entity_id: int, means: str, exclude_pk=None, until: dt.date | None = None) -> Decimal:
    qs = CashEntry.objects.filter(entity_id=entity_id, means=means).exclude(pk=exclude_pk)
    if until:
        qs = qs.filter(date__lte=until)
    return _sum(qs.filter(category__kind="receipt")) - _sum(qs.filter(category__kind="payment"))


def validate_cash(e: CashEntry) -> None:
    require(e.date <= timezone.localdate(), "RG05", _("The date is in the future."), "date")
    if e.category.kind == "payment" and not _p("smt.allow_negative", e.entity_id):
        left = _position(e.entity_id, e.means, e.pk)
        require(e.amount <= left, "RG05", _("Not enough money for this payment: ") + str(left), "amount")
    if not e.pk:
        assign_number(e, module=M, setting="numbering.cash_pattern", name="cash", on=e.date)


def smt_statement(*, entity_id: int, start: dt.date, end: dt.date) -> dict:
    """RG06 statement of receipts and payments by heading, and cash position at both dates."""
    qs = CashEntry.objects.filter(entity_id=entity_id, date__range=(start, end))
    by = qs.values("category__kind", "category__name").annotate(total=Sum("amount")).order_by("category__name")
    receipts = [
        {"heading": r["category__name"], "total": str(r["total"])} for r in by if r["category__kind"] == "receipt"
    ]
    payments = [
        {"heading": r["category__name"], "total": str(r["total"])} for r in by if r["category__kind"] == "payment"
    ]
    tr = _sum(qs.filter(category__kind="receipt"))
    tp = _sum(qs.filter(category__kind="payment"))
    before = start - dt.timedelta(days=1)
    opening = {m: str(_position(entity_id, m, until=before)) for m in ("cash", "bank", "mobile")}
    closing = {m: str(_position(entity_id, m, until=end)) for m in ("cash", "bank", "mobile")}
    return {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "receipts": receipts,
        "payments": payments,
        "total_receipts": str(tr),
        "total_payments": str(tp),
        "balance": str(tr - tp),
        "opening": opening,
        "closing": closing,
    }


# ── Statements from the ledger ───────────────────────────────────────────────────────────────

RESOURCES = [  # (heading, account prefixes) — income of a non-profit entity
    ("Cotisations des membres", ["756"]),
    ("Dons et libéralités", ["758", "7581"]),
    ("Subventions d'exploitation", ["71"]),
    ("Ventes et prestations", ["70"]),
    ("Produits financiers", ["77"]),
    ("Reprises de fonds dédiés", ["789"]),
    ("Autres ressources", ["75", "78", "79"]),
]
USES = [
    ("Achats et consommations", ["60"]),
    ("Services extérieurs", ["61", "62", "63"]),
    ("Impôts et taxes", ["64"]),
    ("Charges de personnel", ["66"]),
    ("Aides et subventions accordées", ["65"]),
    ("Dotations (amortissements, fonds dédiés)", ["68", "69"]),
    ("Charges financières", ["67"]),
]


def resources_and_uses(*, actor, entity_id: int, start: dt.date, end: dt.date) -> dict:
    """RG07 statement of resources and uses (income statement of a non-profit entity) from the ledger."""
    from modules.accounting import permissions as P
    from modules.accounting.models import JournalEntry, JournalLine, Ledger
    from omni.core.permissions import ensure_perm

    ensure_perm(actor, P.VIEW, entity_id=entity_id)
    ledger = Ledger.objects.filter(entity_id=entity_id, is_primary=True).first()
    require(ledger is not None, "RG07", _("No ledger for this entity."))
    qs = (
        JournalLine.objects.filter(
            entry__ledger=ledger, entry__state=JournalEntry.State.POSTED, entry__date__range=(start, end)
        )
        .exclude(entry__kind=JournalEntry.Kind.CLOSING)
        .filter(Q(account__code__startswith="6") | Q(account__code__startswith="7"))
    )
    bal = {
        r["account__code"]: (r["d"] or ZERO) - (r["c"] or ZERO)
        for r in qs.values("account__code").annotate(d=Sum("debit"), c=Sum("credit"))
    }

    def table(rows, sign):
        out, done = [], set()
        for label, prefixes in rows:
            total = ZERO
            for code, v in bal.items():
                if code not in done and any(code.startswith(p) for p in prefixes):
                    total += v * sign
                    done.add(code)
            out.append({"heading": label, "amount": str(total)})
        return out, sum((Decimal(r["amount"]) for r in out), ZERO)

    res, tr = table(RESOURCES, -1)
    use, tu = table(USES, 1)
    return {
        "currency": ledger.currency,
        "resources": res,
        "uses": use,
        "total_resources": str(tr),
        "total_uses": str(tu),
        "result": str(tr - tu),
        "label": _("Surplus") if tr >= tu else _("Deficit"),
    }
