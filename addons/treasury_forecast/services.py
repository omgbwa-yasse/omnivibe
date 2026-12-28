"""13-week cash forecast.

RG01 — the opening cash is the balance of the open cash accounts (module treasury) the day before the first week.
RG02 — inflows and outflows of each week: open forecast items of treasury; when accounting is installed, the
       unmatched receivable (Dr, inflow) and payable (Cr, outflow) lines with a due date — overdue ones fall in
       the first week.
RG03 — scenario: only `collection_rate` % of customer amounts are expected, `collection_delay` days later;
       our payments are shifted by `payment_delay` days.
RG04 — each week gives inflow, outflow, net and closing; the lowest closing and its week are kept, and a negative
       week raises the event treasury_forecast.shortfall.
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.apps import apps

from omni.sector import emit, transition

from .models import Forecast

ZERO = Decimal("0")
CENT = Decimal("0.01")


def _flows(f: Forecast, first: dt.date, last: dt.date):
    from modules.treasury.models import ForecastItem
    for it in ForecastItem.objects.filter(entity_id=f.entity_id, done=False, date__lte=last):
        yield max(it.date, first), Decimal(it.amount), "item"
    if not apps.is_installed("modules.accounting"):
        return
    from django.db.models import F

    from modules.accounting.models import JournalLine
    lines = JournalLine.objects.filter(entry__ledger__entity_id=f.entity_id, entry__state="posted",
                                       matching__isnull=True, due_date__isnull=False,
                                       account__nature__in=("receivable", "payable")).annotate(
        n=F("account__nature"))
    rate = Decimal(f.collection_rate) / 100
    for ln in lines:
        amount = Decimal(ln.debit) - Decimal(ln.credit)
        if ln.n == "receivable":
            if amount <= 0:
                continue
            yield max(ln.due_date + dt.timedelta(days=f.collection_delay), first), amount * rate, "receivable"
        else:
            if amount >= 0:
                continue
            yield max(ln.due_date + dt.timedelta(days=f.payment_delay), first), amount, "payable"


def compute(f: Forecast, *, actor=None, **_):
    from modules.treasury.models import CashAccount
    from modules.treasury.services import balance
    first = f.start - dt.timedelta(days=f.start.weekday())
    last = first + dt.timedelta(weeks=f.weeks) - dt.timedelta(days=1)
    opening = sum((balance(a, first - dt.timedelta(days=1)) for a in
                   CashAccount.objects.filter(entity_id=f.entity_id, closed_at__isnull=True)), ZERO)
    weeks = [{"week": (first + dt.timedelta(weeks=i)).isoformat(), "inflow": ZERO, "outflow": ZERO}
             for i in range(f.weeks)]
    for day, amount, _kind in _flows(f, first, last):
        if day > last:
            continue
        w = weeks[(day - first).days // 7]
        w["inflow" if amount > 0 else "outflow"] += amount
    cash, lowest, low_week, rows = opening, None, "", []
    for w in weeks:
        net = w["inflow"] + w["outflow"]
        cash += net
        if lowest is None or cash < lowest:
            lowest, low_week = cash, w["week"]
        rows.append({"week": w["week"], "inflow": str(w["inflow"].quantize(CENT)),
                     "outflow": str(w["outflow"].quantize(CENT)), "net": str(net.quantize(CENT)),
                     "closing": str(cash.quantize(CENT))})
    f.opening, f.rows, f.lowest = opening.quantize(CENT), rows, (lowest or opening).quantize(CENT)
    transition(f, Forecast.State.DONE, allowed=(Forecast.State.DRAFT, Forecast.State.DONE), action="compute")
    f.save()
    if f.lowest < 0:
        emit("treasury_forecast.shortfall", f, week=low_week, lowest=str(f.lowest))
    return f
