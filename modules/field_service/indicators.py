"""Indicators published by module 77 for dashboards (module 37, omni/indicators.py)."""
from __future__ import annotations

import datetime as dt

from django.db.models import Count
from django.utils.translation import gettext_lazy as _

from omni.indicators import Indicator, Value, register

from . import permissions as perms
from .models import Intervention
from .selectors import report_service, report_times


def _open(*, entity_id, start, end) -> Value:
    qs = Intervention.objects.filter(entity_id=entity_id, status__in=Intervention.OPEN)
    by = {r["status"]: r["n"] for r in qs.values("status").annotate(n=Count("pk"))}
    return Value(qs.count(), series=[(str(Intervention.Status(s).label), by.get(s, 0)) for s in Intervention.OPEN])


def _done(*, entity_id, start, end) -> Value:
    qs = Intervention.objects.filter(entity_id=entity_id, finished_at__date__gte=start, finished_at__date__lte=end)
    per = {r["finished_at__date"]: r["n"] for r in qs.values("finished_at__date").annotate(n=Count("pk"))}
    days = [start + dt.timedelta(days=i) for i in range((end - start).days + 1)]
    return Value(qs.count(), series=[(d.isoformat(), per.get(d, 0)) for d in days])


def _ftf(*, entity_id, start, end) -> Value:
    return Value(report_service(entity_id, start, end)["first_time_fix"])


def _on_time(*, entity_id, start, end) -> Value:
    return Value(report_service(entity_id, start, end)["on_time"])


def _work(*, entity_id, start, end) -> Value:
    r = report_times(entity_id, start, end)
    return Value(r["avg_work"], rows=r["by_type"])


def install() -> None:
    R = perms.REPORT
    for ind in (
        Indicator("field_service.open_interventions", "field_service", _("Open interventions"), R, _open,
                  direction="down", shapes=("kpi", "trend", "bar"), stock=True),
        Indicator("field_service.completed", "field_service", _("Interventions completed"), R, _done,
                  shapes=("kpi", "trend", "line", "bar")),
        Indicator("field_service.first_time_fix", "field_service", _("First-time fix rate"), R, _ftf,
                  unit="percent"),
        Indicator("field_service.on_time", "field_service", _("Arrivals on time"), R, _on_time, unit="percent"),
        Indicator("field_service.avg_work_minutes", "field_service", _("Average time on site (minutes)"), R, _work,
                  direction="down", shapes=("kpi", "trend", "table")),
    ):
        register(ind)
