"""Loans and advances repaid through the payroll.

RG01 — the installment never exceeds `max_ratio` % (default 33, the transferable share) of the base salary of
       the contract in force; an advance is repaid in one installment and never exceeds one month of salary.
RG02 — one advance at a time per employee; a new loan while another is being repaid needs `allow_several`.
RG03 — `post_period` puts, on each open period, one installment per active loan (min(installment, balance)),
       as a variable element of the deduction item `PRET` (created if missing); never twice for one period.
RG04 — when the period is closed (event payroll.closed), the installments are deducted and the loan is repaid
       once its balance reaches zero.
RG05 — a loan with deducted installments is never cancelled.
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import D, RuleError, assign_number, emit, transition

from .models import Installment, Loan

ITEM_CODE = "PRET"


def _setting(entity_id: int, key: str, default):
    try:
        v = get_setting("payroll_loans", key, entity=entity_id)
    except Exception:  # noqa: BLE001
        v = None
    return default if v in (None, "") else v


def base_salary(employee) -> Decimal:
    from modules.hr.models import Contract
    today = timezone.localdate()
    c = (Contract.objects.filter(employee=employee, starts_on__lte=today).exclude(status__in=("draft", "cancelled",
                                                                                                "terminated"))
         .order_by("-starts_on").first())
    return D(c.base_salary) if c else Decimal(0)


def approve(loan: Loan, *, actor=None, **_):
    salary = base_salary(loan.employee)
    if salary <= 0:
        raise RuleError("RG01", "No contract in force: no salary to deduct from.")
    if loan.principal <= 0 or loan.installment <= 0:
        raise RuleError("RG01", "Enter the amount and the installment.", "installment")
    if loan.kind == Loan.Kind.ADVANCE:
        if loan.installment != loan.principal:
            raise RuleError("RG01", "An advance is repaid in one installment.", "installment")
        if loan.principal > salary:
            raise RuleError("RG01", "An advance cannot exceed one month of salary.", "principal")
    else:
        ratio = Decimal(str(_setting(loan.entity_id, "max_ratio", 33)))
        cap = (salary * ratio / 100).quantize(Decimal("1"))
        if loan.installment > cap:
            raise RuleError("RG01", f"The installment exceeds {ratio} % of the salary ({cap}).", "installment")
    others = Loan.objects.filter(employee=loan.employee, state=Loan.State.ACTIVE).exclude(pk=loan.pk)
    if loan.kind == Loan.Kind.ADVANCE and others.filter(kind=Loan.Kind.ADVANCE).exists():
        raise RuleError("RG02", "An advance is already being repaid.")
    if loan.kind == Loan.Kind.LOAN and others.filter(kind=Loan.Kind.LOAN).exists() \
            and not _setting(loan.entity_id, "allow_several", False):
        raise RuleError("RG02", "A loan is already being repaid.")
    transition(loan, Loan.State.ACTIVE, allowed=(Loan.State.DRAFT,), action="approve")
    assign_number(loan, name="payroll_loans.loan", pattern="PRET-{YYYY}-{SEQ:4}")
    loan.save()
    emit("payroll_loans.approved", loan, employee_id=loan.employee_id)
    return loan


def cancel(loan: Loan, *, actor=None, **_):
    if loan.installments.filter(state=Installment.State.DEDUCTED).exists():
        raise RuleError("RG05", "Installments were already deducted: the loan cannot be cancelled.")
    transition(loan, Loan.State.CANCELLED, allowed=(Loan.State.DRAFT, Loan.State.ACTIVE), action="cancel")
    for i in loan.installments.all():
        if i.variable_id:
            i.variable.delete()
        i.delete()
    loan.save()
    return loan


def pay_item(entity_id: int):
    from modules.payroll.models import PayItem, PayItemVersion
    item = PayItem.objects.filter(entity_id=entity_id, code=ITEM_CODE).first()
    if item is None:
        item = PayItem.objects.create(entity_id=entity_id, code=ITEM_CODE, name="Remboursement prêt / avance",
                                      kind=PayItem.Kind.DEDUCTION, order=950)
        PayItemVersion.objects.create(item=item, valid_from="2000-01-01", amount="montant",
                                      source="Add-on payroll_loans")
    return item


@transaction.atomic
def post_period(period) -> int:
    """RG03 — installments of the active loans on this (open) period."""
    from modules.payroll.models import PayPeriod, VariableElement
    if period.status != PayPeriod.Status.OPEN:
        raise RuleError("RG03", "Installments are put on an open period only.")
    item = pay_item(period.entity_id)
    n = 0
    for loan in Loan.objects.filter(entity_id=period.entity_id, state=Loan.State.ACTIVE,
                                    first_month__lte=period.ends_on).select_related("employee"):
        if loan.installments.filter(period=period).exists():
            continue
        pending = sum((i.amount for i in loan.installments.filter(state=Installment.State.PLANNED)), Decimal(0))
        amount = min(loan.installment, loan.balance - pending)
        if amount <= 0:
            continue
        var = VariableElement.objects.create(entity_id=period.entity_id, period=period, employee=loan.employee,
                                             item=item, amount=amount, note=f"loan:{loan.pk} {loan.number}")
        Installment.objects.create(entity_id=period.entity_id, loan=loan, period=period, amount=amount, variable=var)
        n += 1
    return n


def post_open_periods(entity_id: int) -> int:
    from modules.payroll.models import PayPeriod
    return sum(post_period(p) for p in PayPeriod.objects.filter(entity_id=entity_id, status=PayPeriod.Status.OPEN))


def on_closed(event: str, payload: dict) -> None:
    """RG04 — the period is closed: deducted installments reduce the balance."""
    pid = payload.get("period_id") or payload.get("id")
    with transaction.atomic():
        for inst in Installment.objects.select_for_update().filter(period_id=pid, state=Installment.State.PLANNED) \
                .select_related("loan"):
            inst.state = Installment.State.DEDUCTED
            inst.save(update_fields=["state"])
            loan = Loan.objects.select_for_update().get(pk=inst.loan_id)
            loan.repaid = D(loan.repaid) + inst.amount
            if loan.repaid >= loan.principal:
                loan.state = Loan.State.REPAID
                emit("payroll_loans.repaid", loan, employee_id=loan.employee_id)
            loan.save(update_fields=["repaid", "state"])


def schedule(loan: Loan) -> list[dict]:
    """Forecast of the remaining installments (month, amount, balance after)."""
    out, balance, month = [], loan.balance, max(loan.first_month, timezone.localdate().replace(day=1))
    while balance > 0 and len(out) < 120:
        amount = min(loan.installment, balance)
        balance -= amount
        out.append({"month": month.isoformat()[:7], "amount": str(amount), "balance": str(balance)})
        month = (month.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    return out
