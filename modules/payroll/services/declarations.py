"""F18 — declarations defined by the pack (DIPE…), built and frozen at closing."""
from __future__ import annotations

import calendar
import datetime as dt
from decimal import Decimal

from ..models import Declaration, DeclarationType, PayPeriod


def _value(slip, column: str) -> Decimal:
    kind, code = column.split(":", 1)
    if kind == "B":
        return Decimal(slip.bases.get(code) or 0)
    field = "amount" if kind == "I" else "employer_amount"
    return sum((getattr(ln, field) for ln in slip.lines.all() if ln.code == code), Decimal("0"))


def rows_for(period: PayPeriod, columns: list[str]) -> list[dict]:
    out = []
    for slip in period.payslips.select_related("employee").prefetch_related("lines").order_by("employee__last_name"):
        e = slip.employee
        row = {"number": e.number, "name": e.full_name, "social_number": e.social_security_number,
               "payslip": slip.number, "days": str(slip.paid_days)}
        row |= {c: str(_value(slip, c)) for c in columns}
        out.append(row)
    return out


def due_date(period: PayPeriod, due_day: int) -> dt.date:
    end = period.ends_on
    y, m = (end.year + 1, 1) if end.month == 12 else (end.year, end.month + 1)
    return dt.date(y, m, min(due_day, calendar.monthrange(y, m)[1]))


def build_all(period: PayPeriod) -> list[Declaration]:
    out = []
    for dtype in DeclarationType.objects.filter(entity_id=period.entity_id, is_active=True, periodicity="monthly"):
        rows = rows_for(period, dtype.columns)
        totals = {c: str(sum((Decimal(r[c]) for r in rows), Decimal("0"))) for c in dtype.columns}
        d, _c = Declaration.objects.update_or_create(period=period, declaration_type=dtype, defaults={
            "entity_id": period.entity_id, "due_on": due_date(period, dtype.due_day), "columns": dtype.columns,
            "rows": rows, "totals": totals})
        out.append(d)
    return out
