"""Reports of module 25 (R01–R07). Read only; posted entries only.

R01 trial balance · R02 general ledger · R03 balance sheet · R04 income statement (layouts from the country pack)
R05 partner balance with ageing · R06 tax report (collected / deductible per tax) · R07 entries export (CSV)
"""
from __future__ import annotations

import csv
import datetime as dt
import io
from decimal import Decimal

from django.db.models import Q, Sum
from django.utils.translation import gettext as _

from omni.core.currencies import round_money
from omni.core.packs import finance_data

from .models import Account, JournalEntry, JournalLine, Ledger

ZERO = Decimal(0)


def _m(value, currency: str) -> str:
    return str(round_money(value or ZERO, currency))


def _posted(ledger: Ledger):
    return JournalLine.objects.filter(entry__ledger=ledger, entry__state=JournalEntry.State.POSTED)


def trial_balance(ledger: Ledger, start: dt.date, end: dt.date) -> dict:
    """R01 — per account: opening balance, movements of the period, closing balance."""
    qs = _posted(ledger).filter(entry__date__lte=end)
    rows = qs.values("account__code", "account__name", "account__kind").annotate(
        open_d=Sum("debit", filter=Q(entry__date__lt=start)), open_c=Sum("credit", filter=Q(entry__date__lt=start)),
        d=Sum("debit", filter=Q(entry__date__gte=start)), c=Sum("credit", filter=Q(entry__date__gte=start)),
    ).order_by("account__code")
    out, totals = [], {"opening": ZERO, "debit": ZERO, "credit": ZERO, "closing": ZERO}
    for r in rows:
        opening = (r["open_d"] or ZERO) - (r["open_c"] or ZERO)
        debit, credit = r["d"] or ZERO, r["c"] or ZERO
        closing = opening + debit - credit
        totals["opening"] += opening
        totals["debit"] += debit
        totals["credit"] += credit
        totals["closing"] += closing
        out.append({"account": r["account__code"], "name": r["account__name"], "kind": r["account__kind"],
                    "opening": _m(opening, ledger.currency), "debit": _m(debit, ledger.currency),
                    "credit": _m(credit, ledger.currency), "closing": _m(closing, ledger.currency)})
    return {"currency": ledger.currency, "start": start.isoformat(), "end": end.isoformat(), "rows": out,
            "totals": {k: _m(v, ledger.currency) for k, v in totals.items()},
            "balanced": totals["debit"] == totals["credit"]}


def general_ledger(account: Account, start: dt.date, end: dt.date) -> dict:
    """R02 — lines of one account with running balance."""
    before = _posted(account.ledger).filter(account=account, entry__date__lt=start).aggregate(
        d=Sum("debit"), c=Sum("credit"))
    balance = (before["d"] or ZERO) - (before["c"] or ZERO)
    opening = balance
    cur = account.ledger.currency
    rows = []
    for ln in _posted(account.ledger).filter(account=account, entry__date__range=(start, end)).select_related(
            "entry__journal", "matching").order_by("entry__date", "entry__number", "id"):
        balance += ln.debit - ln.credit
        rows.append({"id": ln.pk, "date": ln.entry.date.isoformat(), "number": ln.entry.number,
                     "journal": ln.entry.journal.code, "entry_id": str(ln.entry_id), "label": ln.label,
                     "partner": ln.partner_name or ln.partner_ref, "debit": _m(ln.debit, cur),
                     "credit": _m(ln.credit, cur), "balance": _m(balance, cur),
                     "matching": ln.matching.code if ln.matching else "",
                     "currency": ln.entry.currency, "amount_currency": str(ln.amount_currency)})
    return {"account": account.code, "name": account.name, "reconcilable": account.reconcilable,
            "opening": _m(opening, cur), "closing": _m(balance, cur), "rows": rows}


def statement(ledger: Ledger, kind: str, start: dt.date, end: dt.date) -> dict:
    """R03 / R04 — layout of the country pack: each line sums accounts by prefix (longest prefix wins)."""
    data = finance_data(ledger.entity_id)
    layout = getattr(data, "STATEMENTS", {}).get(kind) if data else None
    if not layout:
        return {"kind": kind, "lines": [], "message": _("The country pack has no layout for this statement.")}
    qs = _posted(ledger).filter(entry__date__lte=end)
    if kind == "income_statement":
        qs = qs.filter(entry__date__gte=start).exclude(entry__kind=JournalEntry.Kind.CLOSING)
    balances = {r["account__code"]: (r["d"] or ZERO) - (r["c"] or ZERO)
                for r in qs.values("account__code").annotate(d=Sum("debit"), c=Sum("credit"))}
    prefixes = sorted(((p, i) for i, line in enumerate(layout) for p in line["prefixes"]), key=lambda x: -len(x[0]))
    amounts = [ZERO] * len(layout)
    for code, bal in balances.items():
        for p, i in prefixes:
            if code.startswith(p):
                amounts[i] += bal
                break
    lines = [{"code": line["code"], "label": line["label"], "side": line["side"],
              "amount": _m(amounts[i] * line["sign"], ledger.currency)} for i, line in enumerate(layout)]
    sides: dict[str, Decimal] = {}
    for i, line in enumerate(layout):
        sides[line["side"]] = sides.get(line["side"], ZERO) + amounts[i] * line["sign"]
    return {"kind": kind, "currency": ledger.currency, "start": start.isoformat(), "end": end.isoformat(),
            "lines": lines, "totals": {k: _m(v, ledger.currency) for k, v in sides.items()}}


def partner_balance(account: Account, on: dt.date) -> dict:
    """R05 — open (unmatched) items per partner, aged by due date (or entry date)."""
    buckets = ("current", "1_30", "31_60", "61_90", "over_90")
    partners: dict[str, dict] = {}
    for ln in _posted(account.ledger).filter(account=account, matching__isnull=True, entry__date__lte=on) \
            .select_related("entry"):
        key = ln.partner_ref or ln.partner_name or "—"
        p = partners.setdefault(key, {"partner": ln.partner_name or key, "partner_ref": ln.partner_ref,
                                      **{b: ZERO for b in buckets}, "total": ZERO})
        late = (on - (ln.due_date or ln.entry.date)).days
        bucket = "current" if late <= 0 else "1_30" if late <= 30 else "31_60" if late <= 60 else \
            "61_90" if late <= 90 else "over_90"
        p[bucket] += ln.balance
        p["total"] += ln.balance
    cur = account.ledger.currency
    rows = [{k: _m(v, cur) if isinstance(v, Decimal) else v for k, v in p.items()}
            for p in sorted(partners.values(), key=lambda x: -abs(x["total"])) if p["total"]]
    return {"account": account.code, "date": on.isoformat(), "rows": rows}


def tax_report(ledger: Ledger, start: dt.date, end: dt.date) -> dict:
    """R06 — per tax: base and amount, split by account kind (collected on liabilities, deductible on assets)."""
    rows = _posted(ledger).filter(entry__date__range=(start, end)).exclude(tax_code="").values(
        "tax_code", "account__code", "account__kind").annotate(
        d=Sum("debit"), c=Sum("credit"), base=Sum("tax_base")).order_by("tax_code", "account__code")
    out, collected, deductible = [], ZERO, ZERO
    for r in rows:
        amount = (r["c"] or ZERO) - (r["d"] or ZERO)
        side = "collected" if amount >= 0 else "deductible"
        if side == "collected":
            collected += amount
        else:
            deductible -= amount
        out.append({"tax": r["tax_code"], "account": r["account__code"], "side": side,
                    "base": _m(abs(r["base"] or ZERO), ledger.currency),
                    "amount": _m(abs(amount), ledger.currency)})
    c = ledger.currency
    return {"start": start.isoformat(), "end": end.isoformat(), "currency": c, "rows": out,
            "collected": _m(collected, c), "deductible": _m(deductible, c), "due": _m(collected - deductible, c)}


COLUMNS = ["journal", "number", "date", "account", "account_name", "partner_ref", "partner", "label", "reference",
           "debit", "credit", "currency", "amount_currency", "matching", "posted_at"]


def export_csv(ledger: Ledger, start: dt.date, end: dt.date) -> str:
    """R07 — one line per entry line (audit file format, posted entries only)."""
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(COLUMNS)
    for ln in _posted(ledger).filter(entry__date__range=(start, end)).select_related(
            "entry__journal", "account", "matching").order_by("entry__journal__code", "entry__number", "id"):
        e = ln.entry
        w.writerow([e.journal.code, e.number, e.date.isoformat(), ln.account.code, ln.account.name, ln.partner_ref,
                    ln.partner_name, ln.label, e.reference, ln.debit, ln.credit, e.currency, ln.amount_currency,
                    ln.matching.code if ln.matching else "", e.posted_at.isoformat() if e.posted_at else ""])
    return buf.getvalue()
