"""Indicators published by module 36 for dashboards (module 37)."""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _

from omni.indicators import Indicator, Value, register

from . import permissions as perms
from .selectors import report_compliance, report_costs, report_deliveries, report_rounds


def _deliveries(*, entity_id, start, end) -> Value:
    return Value(report_deliveries(entity_id, start, end)["delivered"])


def _success(*, entity_id, start, end) -> Value:
    return Value(report_deliveries(entity_id, start, end)["success_rate"])


def _cost_km(*, entity_id, start, end) -> Value:
    return Value(report_costs(entity_id, start, end)["cost_per_km"] or 0)


def _fuel(*, entity_id, start, end) -> Value:
    return Value(report_costs(entity_id, start, end)["fuel"])


def _km(*, entity_id, start, end) -> Value:
    return Value(report_rounds(entity_id, start, end)["km"])


def _blocked(*, entity_id, start, end) -> Value:
    r = report_compliance(entity_id)
    return Value(len({x["vehicle_id"] for x in r["documents_expired"]}))


def install() -> None:
    R = perms.REPORT
    for ind in (
        Indicator("fleet.deliveries", "fleet", _("Deliveries made"), R, _deliveries, shapes=("kpi", "trend", "bar")),
        Indicator("fleet.delivery_success", "fleet", _("Delivery success rate"), R, _success, unit="percent"),
        Indicator("fleet.cost_per_km", "fleet", _("Fleet cost per km"),
                  R, _cost_km, direction="down", unit="currency", domain="finances"),
        Indicator("fleet.fuel_cost", "fleet", _("Fuel cost"),
                  R, _fuel, direction="down", unit="currency", domain="finances"),
        Indicator("fleet.round_km", "fleet", _("Kilometres driven on rounds"), R, _km),
        Indicator("fleet.vehicles_blocked", "fleet", _("Vehicles with expired documents"), R, _blocked,
                  direction="down", stock=True),
    ):
        register(ind)
