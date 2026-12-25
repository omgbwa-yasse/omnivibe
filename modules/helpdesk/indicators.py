"""Indicators published by module 134 for dashboards (module 37, omni/indicators.py)."""
from __future__ import annotations

import datetime as dt

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.indicators import Indicator, Value, register

from . import permissions as perms
from .models import Priority, Ticket
from .selectors import report_backlog, report_licenses, report_sla


def _open(*, entity_id, start, end) -> Value:
    r = report_backlog(entity_id)
    return Value(r["open"], series=[(str(p.label), r["by_priority"].get(p.value, 0)) for p in Priority],
                 rows=[{"priority": str(p.label), "tickets": r["by_priority"].get(p.value, 0)} for p in Priority])


def _breached(*, entity_id, start, end) -> Value:
    return Value(report_backlog(entity_id)["breached"])


def _created(*, entity_id, start, end) -> Value:
    qs = Ticket.objects.filter(entity_id=entity_id, created_at__date__gte=start, created_at__date__lte=end)
    by_day: dict[dt.date, int] = {}
    for created in qs.values_list("created_at", flat=True):
        day = timezone.localtime(created).date()
        by_day[day] = by_day.get(day, 0) + 1
    days = [start + dt.timedelta(days=i) for i in range((end - start).days + 1)]
    return Value(qs.count(), series=[(d.isoformat(), by_day.get(d, 0)) for d in days])


def _sla(key: str):
    def compute(*, entity_id, start, end) -> Value:
        return Value(report_sla(entity_id, start, end)[key])
    return compute


def _licenses(*, entity_id, start, end) -> Value:
    soon = timezone.localdate() + dt.timedelta(days=30)
    rows = [r for r in report_licenses(entity_id) if not r["compliant"] or r["expired"]
            or (r["expires_on"] and r["expires_on"] <= soon)]
    return Value(len(rows), rows=[{**r, "expires_on": r["expires_on"] and r["expires_on"].isoformat()}
                                  for r in rows])


def install() -> None:
    R = perms.REPORT
    for ind in (
        Indicator("helpdesk.open_tickets", "helpdesk", _("Open tickets"), R, _open, direction="down",
                  shapes=("kpi", "trend", "bar", "line", "table"), stock=True),
        Indicator("helpdesk.breached_tickets", "helpdesk", _("Overdue tickets"), R, _breached, direction="down",
                  shapes=("kpi", "trend", "line"), stock=True),
        Indicator("helpdesk.tickets_created", "helpdesk", _("Tickets opened"), R, _created, direction="down",
                  shapes=("kpi", "trend", "bar", "line")),
        Indicator("helpdesk.sla_compliance", "helpdesk", _("Tickets resolved on time"), R, _sla("compliance"),
                  unit="percent", domain="customers"),
        Indicator("helpdesk.avg_resolution_hours", "helpdesk", _("Average resolution time"), R,
                  _sla("avg_resolution_hours"), unit="hours", direction="down"),
        Indicator("helpdesk.satisfaction", "helpdesk", _("User satisfaction (1–5)"), R, _sla("satisfaction"),
                  unit="score", domain="customers"),
        Indicator("helpdesk.license_issues", "helpdesk", _("Licences to watch (over-used, expiring)"),
                  perms.MANAGE_LICENSES, _licenses, direction="down", shapes=("kpi", "table"), stock=True,
                  domain="finances"),
    ):
        register(ind)



