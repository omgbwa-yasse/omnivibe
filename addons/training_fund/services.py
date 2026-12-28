"""Funding of training.

RG01 — the amount requested is more than zero and not above the total cost.
RG02 — approved ≤ requested; received ≤ approved (several payments add up).
RG03 — a refusal or an approval is recorded only on a submitted request.
"""
from __future__ import annotations

from omni.sector import D, RuleError, assign_number, emit, transition

from .models import Funding

F = Funding.State


def submit(f: Funding, *, actor=None, **_):
    if f.requested <= 0 or (f.total_cost and f.requested > f.total_cost):
        raise RuleError("RG01", "The amount requested must be above zero and not above the total cost.", "requested")
    transition(f, F.SUBMITTED, allowed=(F.DRAFT,), action="submit")
    assign_number(f, name="training_fund.funding", pattern="FIN-{YYYY}-{SEQ:4}")
    f.save()
    return f


def approve(f: Funding, *, actor=None, amount=None, reference: str = "", **_):
    a = D(amount if amount not in (None, "") else f.requested)
    if a <= 0 or a > f.requested:
        raise RuleError("RG02", "The amount approved is between zero and the amount requested.", "amount")
    transition(f, F.APPROVED, allowed=(F.SUBMITTED,), action="approve")
    f.approved = a
    f.reference = reference or f.reference
    f.save()
    emit("training_fund.approved", f, amount=str(a))
    return f


def receive(f: Funding, *, actor=None, amount=None, **_):
    a = D(amount or 0)
    if a <= 0 or f.received + a > f.approved:
        raise RuleError("RG02", "The payments cannot go above the amount approved.", "amount")
    if f.state not in (F.APPROVED,):
        raise RuleError("RG02", "Only an approved funding receives payments.")
    f.received += a
    if f.received == f.approved:
        transition(f, F.PAID, allowed=(F.APPROVED,), action="receive")
    f.save()
    return f


def refuse(f: Funding, *, actor=None, **_):
    transition(f, F.REFUSED, allowed=(F.SUBMITTED,), action="refuse")
    f.save()
    return f
