"""RG01 expected to date = credit × elapsed days / days of the budget (P01 « linear »; « full » compares to
the whole credit); RG02 gap = actual − expected (income: expected − actual), in % of expected; RG03 the highest
alert level crossed applies; an alert is raised once per line, level and month (nightly task, N01);
RG04 an alert is closed with an explanation; RG05 profitability: margin = revenue − cost, by product, customer
or analytic section."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import emit, require

from .models import AlertLevel, VarianceAlert

M = "budgets_control"
ZERO = Decimal("0")
CENT = Decimal("0.01")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def expected(line, on: dt.date) -> Decimal:
    from modules.budgets import services as b

    credit = b.credit(line)
    budget = line.budget
    if _p("variance.mode", line.entity_id) == "full":
        return credit
    total = (budget.end - budget.start).days + 1
    elapsed = min(max((on - budget.start).days + 1, 0), total)
    return (credit * elapsed / total).quantize(CENT)


def line_variance(line, on: dt.date) -> dict:
    from modules.budgets import services as b

    exp, act = expected(line, on), b.actual(line)
    is_income = line.kind == "income"
    gap = (exp - act) if is_income else (act - exp)
    pct = (gap / exp * 100).quantize(Decimal("0.1")) if exp else (Decimal("100") if gap > 0 else ZERO)
    level = (
        AlertLevel.objects.filter(entity_id=line.entity_id, is_active=True, threshold__lte=pct)
        .order_by("-threshold")
        .first()
        if gap > 0
        else None
    )
    return {
        "line_id": str(line.pk),
        "code": line.code,
        "label": line.label,
        "kind": line.kind,
        "credit": str(b.credit(line)),
        "expected": str(exp),
        "actual": str(act.quantize(CENT)),
        "gap": str(gap.quantize(CENT)),
        "gap_percent": str(pct),
        "level": level.name if level else None,
        "tone": level.tone if level else None,
        "_level": level,
    }


def variance_report(*, actor, budget, on: dt.date | None = None) -> dict:
    """R01 budget against actual, line by line, at a date."""
    from modules.budgets import permissions as P

    ensure_perm(actor, P.VIEW, entity_id=budget.entity_id)
    on = on or timezone.localdate()
    rows = [line_variance(ln, on) for ln in budget.lines.all().order_by("code")]
    for r in rows:
        r.pop("_level")
    exp = sum((Decimal(r["expected"]) for r in rows if r["kind"] == "expense"), ZERO)
    act = sum((Decimal(r["actual"]) for r in rows if r["kind"] == "expense"), ZERO)
    return {
        "budget": budget.name,
        "date": on.isoformat(),
        "rows": rows,
        "expenses": {"expected": str(exp), "actual": str(act), "gap": str(act - exp)},
        "alerts": sum(1 for r in rows if r["level"]),
    }


def run_controls(*, entity_id: int, on: dt.date | None = None) -> int:
    """A02 nightly control: raise the alerts of the budgets in force (RG03)."""
    from modules.budgets.models import Budget

    on = on or timezone.localdate()
    month = on.replace(day=1)
    created = 0
    for budget in Budget.objects.filter(entity_id=entity_id, status="voted", start__lte=on, end__gte=on):
        for line in budget.lines.all():
            v = line_variance(line, on)
            if not v["_level"]:
                continue
            alert, new = VarianceAlert.objects.get_or_create(
                entity_id=entity_id,
                line_id_ref=str(line.pk),
                level=v["_level"],
                month=month,
                defaults={
                    "line_label": f"{budget.name} · {line.code} {line.label}",
                    "expected": v["expected"],
                    "actual": v["actual"],
                    "gap_percent": v["gap_percent"],
                },
            )
            if new:
                created += 1
                if v["_level"].notify:
                    emit(
                        "budgets_control.alert.raised",
                        {
                            "entity_id": entity_id,
                            "alert_id": alert.pk,
                            "line": alert.line_label,
                            "level": v["_level"].name,
                        },
                    )
    return created


def guard_explain(alert: VarianceAlert, actor, data) -> None:
    text = (data.get("explanation") or alert.explanation or "").strip()
    require(bool(text), "RG04", _("Explain the overrun or the corrective action."))
    alert.explanation = text


# ── Profitability ────────────────────────────────────────────────────────────────────────────


def _sales_lines(entity_id: int, start: dt.date, end: dt.date):
    from modules.sales.models import SalesLine

    return SalesLine.objects.filter(
        entity_id=entity_id,
        document__kind__in=["invoice", "credit_note"],
        document__state__in=["posted", "partial", "paid"],
        document__date__range=(start, end),
    ).select_related("product", "document__customer")


def profitability(*, actor, entity_id: int, start: dt.date, end: dt.date, by: str = "product") -> dict:
    """R02 margin by product or by customer from the invoices (cost = product cost price × quantity);
    by « section », from the analytic lines (income − expenses of each section, e.g. each project)."""
    from modules.budgets import permissions as P

    ensure_perm(actor, P.VIEW, entity_id=entity_id)
    rows: dict[str, dict] = {}
    if by == "section":
        from modules.analytic.models import AnalyticLine

        for r in AnalyticLine.objects.filter(entity_id=entity_id, date__range=(start, end)).values(
            "section__code", "section__name", "account_code", "amount"
        ):
            key = f"{r['section__code']} {r['section__name']}"
            row = rows.setdefault(key, {"revenue": ZERO, "cost": ZERO})
            if r["account_code"].startswith("7"):
                row["revenue"] -= r["amount"]
            elif r["account_code"].startswith("6"):
                row["cost"] += r["amount"]
    else:
        require(by in ("product", "customer"), "RG05", _("Unknown grouping."))
        for ln in _sales_lines(entity_id, start, end):
            sign = -1 if ln.document.kind == "credit_note" else 1
            key = (
                (str(ln.product) if ln.product_id else ln.label)
                if by == "product"
                else (str(ln.document.customer) if ln.document.customer_id else _("Walk-in customers"))
            )
            row = rows.setdefault(key, {"revenue": ZERO, "cost": ZERO})
            row["revenue"] += sign * ln.subtotal
            if ln.product_id:
                row["cost"] += sign * ln.quantity * Decimal(ln.product.purchase_price or 0)
    out = []
    for key, r in rows.items():
        margin = r["revenue"] - r["cost"]
        out.append(
            {
                "name": key,
                "revenue": str(r["revenue"].quantize(CENT)),
                "cost": str(r["cost"].quantize(CENT)),
                "margin": str(margin.quantize(CENT)),
                "rate": str((margin / r["revenue"] * 100).quantize(Decimal("0.1"))) if r["revenue"] else None,
            }
        )
    out.sort(key=lambda r: Decimal(r["margin"]), reverse=True)
    return {"by": by, "start": start.isoformat(), "end": end.isoformat(), "rows": out}
