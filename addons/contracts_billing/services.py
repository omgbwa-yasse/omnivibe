"""RG01 the schedule covers the term of the contract: one installment per month (monthly), per year (yearly) or a
single one (once), due on the first day of its period; RG02 P01 total: the amount is split evenly, the remainder on
the last installment; per_period: each installment is the amount; RG03 only planned installments are rebuilt,
invoiced ones are kept; RG04 an installment is invoiced once, on or after its due date (minus P03 days);
RG05 termination cancels the planned installments after the termination date."""

from __future__ import annotations

import calendar
import datetime as dt
from decimal import ROUND_DOWN, Decimal

from django.db import transaction
from django.utils import timezone

from modules.contracts.models import Contract
from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.settings import get_setting
from omni.vertical import bill

from .models import Installment

NAME = "contracts_billing"
ST = Installment.State


def _add_months(d: dt.date, n: int) -> dt.date:
    y, m = divmod(d.month - 1 + n, 12)
    y, m = d.year + y, m + 1
    return dt.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def periods(c: Contract) -> list[tuple[dt.date, dt.date]]:
    start = c.start_date
    end = c.end_date or _add_months(start, 12) - dt.timedelta(days=1)
    if c.periodicity == "once":
        return [(start, end)]
    step = 1 if c.periodicity == "monthly" else 12
    out, d = [], start
    while d <= end:
        nxt = _add_months(d, step)
        out.append((d, min(nxt - dt.timedelta(days=1), end)))
        d = nxt
    return out


@transaction.atomic
def schedule(c: Contract) -> list[Installment]:
    if c.state != Contract.State.ACTIVE or not c.amount:
        return []
    kept = {i.due_on: i for i in c.installments.exclude(state=ST.PLANNED)}
    c.installments.filter(state=ST.PLANNED).delete()
    todo = [(a, b) for a, b in periods(c) if a not in kept]
    mode = str(get_setting(NAME, "amount_mode", entity=c.entity_id) or "total")
    if mode == "per_period":
        amounts = [Decimal(c.amount)] * len(todo)
    else:
        remaining = Decimal(c.amount) - sum((i.amount for i in kept.values() if i.state == ST.INVOICED), Decimal(0))
        n = len(todo)
        each = (remaining / n).quantize(Decimal("1"), ROUND_DOWN) if n else Decimal(0)
        amounts = [each] * (n - 1) + [remaining - each * (n - 1)] if n else []
    return [
        Installment.objects.create(entity_id=c.entity_id, contract=c, due_on=a, period_end=b, amount=amt)
        for (a, b), amt in zip(todo, amounts, strict=True)
        if amt > 0
    ]


def on_signed(event: str, payload: dict) -> None:
    if not is_enabled(NAME, payload.get("entity_id")):
        return
    c = Contract.objects.filter(pk=payload.get("id")).first()
    if c is not None:
        schedule(c)


def on_terminated(event: str, payload: dict) -> None:
    c = Contract.objects.filter(pk=payload.get("id")).first()
    if c is not None:
        cut = c.terminated_on or timezone.localdate()
        c.installments.filter(state=ST.PLANNED, due_on__gt=cut).update(state=ST.CANCELLED)


def invoice(i: Installment, *, actor=None) -> Installment:
    with transaction.atomic():
        i = Installment.objects.select_for_update().select_related("contract__party").get(pk=i.pk)
        if i.state != ST.PLANNED:
            return i
        c = i.contract
        rate = Decimal(str(get_setting(NAME, "tax_rate", entity=i.entity_id) or "0"))
        label = f"{c.title} — contrat {c.number}, du {i.due_on:%d/%m/%Y} au {i.period_end:%d/%m/%Y}"
        i.invoice = bill(
            entity_id=i.entity_id,
            customer=c.party,
            actor=actor,
            origin=f"contracts:{c.pk}:{i.due_on}",
            lines=[{"label": label[:255], "quantity": 1, "unit_price": i.amount, "tax_rate": rate}],
        )
        i.state = ST.INVOICED
        i.save(update_fields=["invoice", "state"])
        audit.log(
            actor=actor,
            action="contracts_billing.invoiced",
            obj=c,
            entity_id=i.entity_id,
            data={"due_on": i.due_on.isoformat(), "amount": str(i.amount), "invoice": i.invoice.number},
        )
    return i


def run(entity_id: int, *, on: dt.date | None = None, actor=None) -> int:
    on = on or timezone.localdate()
    ahead = int(get_setting(NAME, "days_before", entity=entity_id) or 0)
    due = Installment.objects.filter(
        entity_id=entity_id,
        state=ST.PLANNED,
        contract__state=Contract.State.ACTIVE,
        due_on__lte=on + dt.timedelta(days=ahead),
    )
    return sum(1 for i in due if invoice(i, actor=actor).state == ST.INVOICED)


def rows(entity_id: int, *, state: str = "") -> list[dict]:
    qs = Installment.objects.filter(entity_id=entity_id).select_related("contract__party", "invoice")
    if state:
        qs = qs.filter(state=state)
    return [
        {
            "id": i.pk,
            "contract_id": str(i.contract_id),
            "contract": i.contract.number or i.contract.title,
            "title": i.contract.title,
            "party": str(i.contract.party),
            "due_on": i.due_on.isoformat(),
            "period_end": i.period_end.isoformat(),
            "amount": str(i.amount),
            "state": i.state,
            "state_label": i.get_state_display(),
            "invoice": i.invoice.number if i.invoice else "",
            "invoice_id": i.invoice_id,
        }
        for i in qs.order_by("due_on")[:300]
    ]
