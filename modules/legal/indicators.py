"""Indicators published by module 117 for dashboards (module 37, omni/indicators.py)."""
from __future__ import annotations

from django.db.models import Sum
from django.utils.translation import gettext_lazy as _

from omni.indicators import Indicator, Value, register

from . import permissions as perms
from .models import Cost, Kind, Matter
from .selectors import report_agenda, report_exposure, report_outcomes, report_portfolio


def _open(*, entity_id, start, end) -> Value:
    r = report_portfolio(entity_id)
    return Value(r["open"], series=[(str(k.label), r["by_kind"].get(k.value, 0)) for k in Kind])


def _exposure(*, entity_id, start, end) -> Value:
    r = report_exposure(entity_id)
    return Value(r["claimed"], series=[(str(Matter.Risk(x["risk"]).label), x["claimed"]) for x in r["by_risk"]])


def _provisions(*, entity_id, start, end) -> Value:
    return Value(report_exposure(entity_id)["provision"])


def _overdue(*, entity_id, start, end) -> Value:
    return Value(report_agenda(entity_id)["overdue"])


def _costs(*, entity_id, start, end) -> Value:
    qs = Cost.objects.filter(entity_id=entity_id, spent_on__gte=start, spent_on__lte=end)
    return Value(qs.aggregate(s=Sum("amount"))["s"] or 0,
                 series=[(str(Cost.Kind(r["kind"]).label), r["s"])
                         for r in qs.values("kind").annotate(s=Sum("amount"))])


def _success(*, entity_id, start, end) -> Value:
    return Value(report_outcomes(entity_id, start, end)["success_rate"])


def install() -> None:
    R = perms.REPORT
    for ind in (
        Indicator("legal.open_matters", "legal", _("Open legal matters"), R, _open, direction="down",
                  shapes=("kpi", "trend", "bar"), stock=True),
        Indicator("legal.exposure", "legal", _("Litigation exposure (amount claimed)"), R, _exposure,
                  unit="currency", direction="down", shapes=("kpi", "trend", "bar"), stock=True),
        Indicator("legal.provisions", "legal", _("Provisions for litigation"), R, _provisions, unit="currency",
                  direction="down", stock=True),
        Indicator("legal.overdue_deadlines", "legal", _("Overdue procedural deadlines"), R, _overdue,
                  direction="down", stock=True),
        Indicator("legal.costs", "legal", _("Legal costs"), R, _costs, unit="currency", direction="down",
                  shapes=("kpi", "trend", "bar")),
        Indicator("legal.success_rate", "legal", _("Litigation success rate"), R, _success, unit="percent"),
    ):
        register(ind)
