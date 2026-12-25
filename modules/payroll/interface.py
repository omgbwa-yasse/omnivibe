"""Public interface of module 32 for the other modules and add-ons (accounting link, bank transfer, portal)."""
from __future__ import annotations

from .models import PayPeriod, Payslip


def closed_payslips(employee_id, year: int | None = None):
    """Closed payslips of an employee (payroll portal)."""
    qs = Payslip.objects.filter(employee_id=employee_id, period__status=PayPeriod.Status.CLOSED)
    return qs.filter(period__starts_on__year=year) if year else qs


def journal(period_id) -> list[dict]:
    """Totals per item with the accounts (payroll_accounting_link)."""
    from .services.reports import journal as _journal
    return _journal(PayPeriod.objects.get(pk=period_id))


def net_to_pay(period_id) -> list[dict]:
    """Net per employee of a closed period (payroll_bank_transfer)."""
    return [{"employee_id": str(s.employee_id), "number": s.number, "net": str(s.net)}
            for s in Payslip.objects.filter(period_id=period_id, period__status=PayPeriod.Status.CLOSED)]
