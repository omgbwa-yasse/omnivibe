"""Module 76 Contrats. Public interface: sign, renew, terminate, amend, consume(contract, amount), expiring().

RG01 an end date follows the start date; RG02 only a draft is signed (number assigned);
RG03 renewal extends by the type's term; RG04 termination needs a reason; RG05 consumption never exceeds
the contract amount (prepaid contracts, e.g. funeral provision); RG06 expire_due() expires or renews
(tacit renewal) contracts past their end date.
"""
from __future__ import annotations

import datetime as dt

from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import D, RuleError, assign_number, emit, transition

from .models import Amendment, Contract

C = Contract.State


@transaction.atomic
def sign(c: Contract, *, actor=None, signed_on: dt.date | None = None) -> Contract:
    if c.end_date is None:
        c.end_date = c.start_date + relativedelta(months=c.type.default_months) - dt.timedelta(days=1)
    if c.end_date < c.start_date:
        raise RuleError("RG01", "La fin précède le début.", "end_date")
    transition(c, C.ACTIVE, allowed={C.DRAFT}, action="sign")
    c.signed_on = signed_on or timezone.localdate()
    assign_number(c, name="contracts.contract",
                  pattern=get_setting("contracts", "numbering.contract_pattern", entity=c.entity))
    c.save()
    emit("contract.signed", c)
    return c


@transaction.atomic
def renew(c: Contract, *, actor=None, months: int | None = None) -> Contract:
    transition(c, C.ACTIVE, allowed={C.ACTIVE, C.EXPIRED}, action="renew")
    c.end_date = c.end_date + relativedelta(months=months or c.type.default_months)
    c.save()
    emit("contract.renewed", c, end_date=c.end_date.isoformat())
    return c


@transaction.atomic
def terminate(c: Contract, *, reason: str = "", actor=None, on: dt.date | None = None) -> Contract:
    if not reason.strip():
        raise RuleError("RG04", "Motif de résiliation obligatoire.", "reason")
    transition(c, C.TERMINATED, allowed={C.ACTIVE}, action="terminate")
    c.terminated_on, c.termination_reason = on or timezone.localdate(), reason
    c.save()
    emit("contract.terminated", c)
    return c


@transaction.atomic
def amend(c: Contract, *, description: str, new_end_date=None, new_amount=None, actor=None) -> Amendment:
    if c.state != C.ACTIVE:
        raise RuleError("RG02", "Seul un contrat en vigueur peut faire l'objet d'un avenant.")
    am = Amendment.objects.create(entity=c.entity, contract=c, date=timezone.localdate(), description=description,
                                  new_end_date=new_end_date, new_amount=new_amount, created_by=actor)
    if new_end_date:
        c.end_date = new_end_date
    if new_amount is not None:
        c.amount = D(new_amount)
    c.save()
    return am


@transaction.atomic
def consume(c: Contract, *, amount, actor=None) -> Contract:
    c = Contract.objects.select_for_update().get(pk=c.pk)
    if c.state != C.ACTIVE:
        raise RuleError("RG05", "Contrat non actif.")
    if c.consumed + D(amount) > c.amount:
        raise RuleError("RG05", f"Montant disponible dépassé ({c.amount - c.consumed}).", "amount")
    c.consumed += D(amount)
    c.save(update_fields=["consumed", "updated_at"])
    return c


def expiring(entity) -> list[Contract]:
    days = int(get_setting("contracts", "alerts.days_before_end", entity=entity))
    limit = timezone.localdate() + dt.timedelta(days=days)
    return list(Contract.objects.filter(entity=entity, state=C.ACTIVE, end_date__lte=limit))


@transaction.atomic
def expire_due(entity) -> int:
    n = 0
    for c in Contract.objects.filter(entity=entity, state=C.ACTIVE, end_date__lt=timezone.localdate()):
        if c.type.auto_renew:
            renew(c)
        else:
            c.state = C.EXPIRED
            c.save(update_fields=["state", "updated_at"])
        n += 1
    return n
