"""Indicators published by module 35 for dashboards (module 37, omni/indicators.py)."""
from __future__ import annotations

from decimal import Decimal

from django.utils.translation import gettext_lazy as _

from omni.indicators import Indicator, Value, register

from . import permissions as perms
from .selectors import backlog, costs_by_equipment, preventive_ratio, reliability


def _open(*, entity_id, start, end) -> Value:
    r = backlog(entity_id)
    return Value(r["open"], series=sorted(r["by_priority"].items()),
                 rows=[{"status": k, "orders": v} for k, v in sorted(r["by_status"].items())])


def _overdue(*, entity_id, start, end) -> Value:
    return Value(backlog(entity_id)["overdue"])


def _preventive(*, entity_id, start, end) -> Value:
    return Value(preventive_ratio(entity_id, start, end)["preventive_ratio"])


def _availability(*, entity_id, start, end) -> Value:
    rows = reliability(entity_id, start, end)
    avg = (sum((r["availability"] for r in rows), Decimal(0)) / len(rows)).quantize(Decimal("0.01")) \
        if rows else None
    return Value(avg, series=[(r["code"], r["availability"]) for r in rows[:10]],
                 rows=[{k: str(v) if isinstance(v, Decimal) else v for k, v in r.items()} for r in rows[:20]])


def _costs(*, entity_id, start, end) -> Value:
    rows = costs_by_equipment(entity_id, start, end)
    total = sum((Decimal(str(r.get("total", 0))) for r in rows), Decimal(0))
    return Value(total, series=[(r["code"] or "—", r.get("total")) for r in rows[:10]],
                 rows=[{k: str(v) if isinstance(v, Decimal) else v for k, v in r.items()} for r in rows[:20]])


def install() -> None:
    R = perms.REPORT
    for ind in (
        Indicator("maintenance.open_work_orders", "maintenance", _("Open work orders"), R, _open,
                  direction="down", shapes=("kpi", "trend", "bar", "line", "table"), stock=True),
        Indicator("maintenance.overdue_work_orders", "maintenance", _("Overdue work orders"), R, _overdue,
                  direction="down", shapes=("kpi", "trend", "line"), stock=True),
        Indicator("maintenance.preventive_ratio", "maintenance", _("Share of planned maintenance"), R,
                  _preventive, unit="percent"),
        Indicator("maintenance.availability", "maintenance", _("Average equipment availability"), R,
                  _availability, unit="percent", shapes=("kpi", "trend", "bar", "table")),
        Indicator("maintenance.costs", "maintenance", _("Maintenance costs"), R, _costs, unit="currency",
                  direction="down", domain="finances", shapes=("kpi", "trend", "bar", "table")),
    ):
        register(ind)
