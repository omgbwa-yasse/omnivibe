"""Indicators published by module 125 for dashboards (module 37)."""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _

from omni.indicators import Indicator, Value, register

from . import permissions as perms
from .models import Breach
from .selectors import report_breaches, report_registry, report_requests


def _open(*, entity_id, start, end) -> Value:
    return Value(report_requests(entity_id, start, end)["open"])


def _overdue(*, entity_id, start, end) -> Value:
    return Value(report_requests(entity_id, start, end)["overdue"])


def _on_time(*, entity_id, start, end) -> Value:
    return Value(report_requests(entity_id, start, end)["on_time_rate"])


def _breaches(*, entity_id, start, end) -> Value:
    r = report_breaches(entity_id, start, end)
    return Value(r["total"], series=[(str(Breach.Risk(k).label), v) for k, v in r["by_risk"].items()])


def _notified(*, entity_id, start, end) -> Value:
    return Value(report_breaches(entity_id, start, end)["on_time_rate"])


def _reviews(*, entity_id, start, end) -> Value:
    return Value(report_registry(entity_id)["review_overdue"])


def install() -> None:
    R = perms.REPORT
    for ind in (
        Indicator("privacy.open_requests", "privacy", _("Open data subject requests"), R, _open, stock=True),
        Indicator("privacy.overdue_requests", "privacy", _("Overdue data subject requests"), R, _overdue,
                  direction="down", stock=True),
        Indicator("privacy.requests_on_time", "privacy", _("Requests answered on time"), R, _on_time,
                  unit="percent"),
        Indicator("privacy.breaches", "privacy", _("Personal data breaches"), R, _breaches, direction="down",
                  shapes=("kpi", "trend", "bar")),
        Indicator("privacy.breaches_notified_on_time", "privacy", _("Breaches notified on time"), R, _notified,
                  unit="percent"),
        Indicator("privacy.reviews_overdue", "privacy", _("Processing reviews overdue"), R, _reviews,
                  direction="down", stock=True),
    ):
        register(ind)
