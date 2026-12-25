"""F17 / F19 — R01 ledger, R02 journal, R03 payroll cost, R04 contributions per agency, R06 year to date,
R07 month-to-month gaps, R08 anomalies. Only payslips the reader may see (`can_see`) are included."""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from ..models import PayAnomaly, PayItem, PayPeriod, Payslip, PayslipLine

Z = Decimal("0")


def _slips(period: PayPeriod, unit_id: int | None = None):
    qs = period.payslips.select_related("employee").prefetch_related("lines")
    return qs.filter(unit_id_at=unit_id) if unit_id else qs


def ledger(period: PayPeriod, unit_id: int | None = None) -> dict:
    """R01 — employees × printable items."""
    slips = list(_slips(period, unit_id))
    codes: dict[str, tuple[int, str]] = {}
    rows = []
    for s in slips:
        row = {"number": s.employee.number, "employee": s.employee.full_name, "payslip": s.number,
               "gross": str(s.gross), "deductions": str(s.deductions), "net": str(s.net),
               "employer_charges": str(s.employer_charges)}
        for ln in s.lines.all():
            if ln.printable:
                codes[ln.code] = (ln.order, ln.label if "recall" not in ln.trace else ln.code)
                row[ln.code] = str(Decimal(row.get(ln.code, "0")) + ln.amount)
        rows.append(row)
    columns = [c for c, _v in sorted(codes.items(), key=lambda kv: kv[1][0])]
    return {"columns": columns, "labels": {c: codes[c][1] for c in columns}, "rows": rows}


def journal(period: PayPeriod) -> list[dict]:
    """R02 — totals per item (employee, employer) with the accounts of the version."""
    out: dict[str, dict] = {}
    for ln in PayslipLine.objects.filter(payslip__period=period).select_related("item"):
        r = out.setdefault(ln.code, {"code": ln.code, "label": ln.item.name, "kind": ln.kind, "order": ln.order,
                                     "employee": Z, "employer": Z})
        r["employee"] += ln.amount
        r["employer"] += ln.employer_amount
    from .references import version_at
    rows = sorted(out.values(), key=lambda r: r["order"])
    for r in rows:
        v = version_at(PayItem.objects.get(entity_id=period.entity_id, code=r["code"]), period.ends_on)
        r["debit"], r["credit"] = (v.account_debit, v.account_credit) if v else ("", "")
        r["employee"], r["employer"] = str(r["employee"]), str(r["employer"])
        del r["order"]
    return rows


def cost(period: PayPeriod) -> dict:
    """R03 — payroll mass and employer cost, total and per unit."""
    per_unit: dict = defaultdict(lambda: {"headcount": 0, "gross": Z, "net": Z, "employer_charges": Z})
    from omni.core.models import Unit
    names = dict(Unit.objects.filter(entity_id=period.entity_id).values_list("pk", "name"))
    for s in period.payslips.all():
        u = per_unit[names.get(s.unit_id_at, "—")]
        u["headcount"] += 1
        u["gross"] += s.gross
        u["net"] += s.net
        u["employer_charges"] += s.employer_charges
    rows = [{"unit": k, **{kk: str(vv) for kk, vv in v.items()},
             "employer_cost": str(v["gross"] + v["employer_charges"])} for k, v in sorted(per_unit.items())]
    total = {k: str(sum((Decimal(r[k]) for r in rows), Z)) for k in ("gross", "net", "employer_charges",
                                                                      "employer_cost")}
    return {"headcount": sum(r["headcount"] for r in rows), **total, "units": rows}


def contributions(period: PayPeriod) -> list[dict]:
    """R04 — per agency: employee and employer parts."""
    out: dict[str, dict] = {}
    for ln in PayslipLine.objects.filter(payslip__period=period, item__agency__isnull=False).select_related(
            "item__agency"):
        a = out.setdefault(ln.item.agency.code, {"agency": ln.item.agency.name, "employee": Z, "employer": Z})
        a["employee"] += ln.amount
        a["employer"] += ln.employer_amount
    return [{"code": k, "agency": v["agency"], "employee": str(v["employee"]), "employer": str(v["employer"]),
             "total": str(v["employee"] + v["employer"])} for k, v in sorted(out.items())]


def year_to_date(entity_id: int, year: int) -> list[dict]:
    """R06 — per employee, closed payslips of the year (annual summary)."""
    per: dict = {}
    for s in Payslip.objects.filter(entity_id=entity_id, period__status=PayPeriod.Status.CLOSED,
                                    period__starts_on__year=year).select_related("employee"):
        r = per.setdefault(s.employee_id, {"number": s.employee.number, "employee": s.employee.full_name,
                                           "months": 0, "gross": Z, "taxable": Z, "net": Z})
        r["months"] += 1
        r["gross"] += s.gross
        r["taxable"] += Decimal(s.bases.get("IMPOSABLE") or 0)
        r["net"] += s.net
    return [{k: (str(v) if isinstance(v, Decimal) else v) for k, v in r.items()}
            for r in sorted(per.values(), key=lambda r: r["employee"])]


def gaps(period: PayPeriod) -> list[dict]:
    """R07 — net of this period against the previous closed payslip of each employee."""
    rows = []
    for s in period.payslips.select_related("employee"):
        prev = Payslip.objects.filter(employee=s.employee, period__status=PayPeriod.Status.CLOSED,
                                      period__starts_on__lt=period.starts_on).order_by("-period__starts_on").first()
        if prev:
            diff = s.net - prev.net
            rows.append({"employee": s.employee.full_name, "previous": str(prev.net), "current": str(s.net),
                         "difference": str(diff),
                         "percent": str(round(diff * 100 / prev.net, 1)) if prev.net else ""})
    return sorted(rows, key=lambda r: -abs(Decimal(r["difference"])))


def anomalies(period: PayPeriod) -> list[dict]:
    """R08."""
    return [{"id": str(a.pk), "employee": a.employee.full_name, "code": a.code, "blocking": a.blocking,
             "message": a.message, "acknowledged": bool(a.acknowledged_at), "note": a.note}
            for a in PayAnomaly.objects.filter(period=period).select_related("employee")]
