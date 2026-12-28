"""Public expenditure chain (regime of public finance: administrative phase by the authorising officer, accounting
phase by the public accountant).

RG01 — visa of financial control first: the commitment must fit the available credit of its line.
RG02 — liquidation states the service done (date not in the future) and an amount ≤ the commitment.
RG03 — the payment order is numbered (OP-YYYY-NNNN) by the authorising officer.
RG04 — separation of functions: the public accountant who pays is neither the authorising officer who ordered nor
       the person who liquidated; financial control is not the authorising officer.
RG05 — payment ≤ amount ordered (liquidated); a rejection at any stage before payment needs a reason.
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.utils import timezone

from omni.sector import D, RuleError, assign_number, emit, transition

from .models import Expenditure

S = Expenditure.Stage


def _u(actor):
    return actor if getattr(actor, "pk", None) else None


def _same(a, b_id) -> bool:
    return bool(b_id) and getattr(a, "pk", None) == b_id


def visa(e: Expenditure, *, actor=None, **_):
    from modules.budgets.services import execution
    ex = execution(e.commitment.line)
    if Decimal(ex["available"]) < 0:
        raise RuleError("RG01", "The line has no credit left for this commitment.")
    transition(e, S.VISA, allowed=(S.PROPOSED,), action="visa", field="stage")
    assign_number(e, name="budgets_public_sector.expenditure", pattern="DEP-{YYYY}-{SEQ:4}")
    e.visa_by = _u(actor)
    e.save()
    return e


def liquidate(e: Expenditure, *, actor=None, amount=None, service_done_on=None, **_):
    a = D(amount if amount not in (None, "") else e.commitment.amount)
    if a <= 0 or a > e.commitment.amount:
        raise RuleError("RG02", "The amount liquidated is between zero and the commitment.", "amount")
    done = dt.date.fromisoformat(str(service_done_on)) if service_done_on else timezone.localdate()
    if done > timezone.localdate():
        raise RuleError("RG02", "The service cannot be done in the future.", "service_done_on")
    transition(e, S.LIQUIDATED, allowed=(S.VISA,), action="liquidate", field="stage")
    e.liquidated, e.service_done_on, e.liquidated_by = a, done, _u(actor)
    e.save()
    return e


def order(e: Expenditure, *, actor=None, **_):
    if _same(actor, e.visa_by_id):
        raise RuleError("RG04", "Financial control and the authorising officer are different persons.")
    transition(e, S.ORDERED, allowed=(S.LIQUIDATED,), action="order", field="stage")
    e.ordered_by = _u(actor)
    e.order_number = assign_number(e, name="budgets_public_sector.order", pattern="OP-{YYYY}-{SEQ:4}",
                                   field="order_number")
    e.save()
    emit("budgets_public_sector.ordered", e, amount=str(e.liquidated))
    return e


def pay(e: Expenditure, *, actor=None, amount=None, **_):
    if _same(actor, e.ordered_by_id) or _same(actor, e.liquidated_by_id):
        raise RuleError("RG04", "The public accountant is not the authorising officer nor the liquidator.")
    a = D(amount if amount not in (None, "") else e.liquidated)
    if a <= 0 or a > e.liquidated:
        raise RuleError("RG05", "The payment cannot go above the amount ordered.", "amount")
    transition(e, S.PAID, allowed=(S.ORDERED,), action="pay", field="stage")
    e.paid, e.paid_by = a, _u(actor)
    e.save()
    emit("budgets_public_sector.paid", e, amount=str(a))
    return e


def reject(e: Expenditure, *, actor=None, reason: str = "", **_):
    if not reason.strip():
        raise RuleError("RG05", "Give the reason of the rejection.", "reason")
    transition(e, S.REJECTED, allowed=(S.PROPOSED, S.VISA, S.LIQUIDATED, S.ORDERED), action="reject", field="stage")
    e.rejection = reason[:300]
    e.save()
    return e
