"""Employee payslip portal.

RG01 — an employee sees only his own closed payslips (never a period in preparation).
RG02 — every download is counted; the first one is the acknowledgement of receipt, kept for HR.
RG03 — year-to-date figures come from the closed payslips of the year only.
"""
from __future__ import annotations

from decimal import Decimal

from django.db.models import F
from django.utils import timezone

from .models import PayslipRead


def employee_of(user, entity_id: int | None = None):
    from modules.hr.models import Employee
    qs = Employee.objects.filter(user=user).exclude(status="draft")
    if entity_id:
        qs = qs.filter(entity_id=entity_id)
    return qs.order_by("-pk").first()


def payslips(employee, year: int | None = None) -> list[dict]:
    from modules.payroll.interface import closed_payslips
    read = dict(PayslipRead.objects.filter(employee=employee).values_list("payslip_id", "first_read_at"))
    rows = closed_payslips(employee.pk, year).select_related("period").order_by("-period__starts_on")
    return [{"id": s.pk, "month": s.period.starts_on.isoformat()[:7], "payment_date": s.period.payment_date.isoformat(),
             "gross": str(s.gross), "net": str(s.net),
             "read_at": read[s.pk].isoformat() if s.pk in read else None} for s in rows]


def summary(employee, year: int) -> dict:
    from modules.payroll.interface import closed_payslips
    from modules.payroll.models import PayslipLine
    slips = list(closed_payslips(employee.pk, year))
    lines = PayslipLine.objects.filter(payslip__in=slips)
    by_kind: dict[str, Decimal] = {}
    for kind, amount in lines.values_list("kind", "amount"):
        by_kind[kind] = by_kind.get(kind, Decimal(0)) + (amount or 0)
    return {"year": year, "payslips": len(slips),
            "gross": str(sum((s.gross for s in slips), Decimal(0))),
            "net": str(sum((s.net for s in slips), Decimal(0))),
            "deductions": str(by_kind.get("deduction", Decimal(0)) + by_kind.get("contribution", Decimal(0))),
            "taxes": str(by_kind.get("tax", Decimal(0)))}


def pdf_for(employee, payslip_id) -> tuple[bytes, str] | None:
    from modules.payroll.interface import closed_payslips
    from modules.payroll.pdf import payslip_pdf
    slip = closed_payslips(employee.pk).select_related("period").filter(pk=payslip_id).first()
    if slip is None:
        return None
    row, created = PayslipRead.objects.get_or_create(payslip=slip, defaults={"employee": employee,
                                                                             "entity_id": employee.entity_id})
    PayslipRead.objects.filter(pk=row.pk).update(count=F("count") + 1, last_read_at=timezone.now())
    return payslip_pdf(slip), f"bulletin-{slip.period.starts_on.isoformat()[:7]}.pdf"


def reads(period_id) -> list[dict]:
    """For HR: who opened the payslips of a period."""
    from modules.payroll.models import Payslip
    read = {r.payslip_id: r for r in PayslipRead.objects.filter(payslip__period_id=period_id)}
    out = []
    for s in Payslip.objects.filter(period_id=period_id).select_related("employee"):
        r = read.get(s.pk)
        out.append({"employee": s.employee.full_name, "employee_id": s.employee_id,
                    "read_at": r.first_read_at.isoformat() if r else None, "count": r.count if r else 0})
    return out
