"""Indicators published by module 38 for dashboards (module 37, omni/indicators.py)."""
from __future__ import annotations

import datetime as dt

from django.db.models import Count
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.indicators import Indicator, Value, register

from . import permissions as perms
from .models import Action, NonConformity
from .selectors import report_actions, report_ncs, report_objectives


def _open_ncs(*, entity_id, start, end) -> Value:
    from .models import Severity
    r = report_ncs(entity_id, start, end)
    sev = r["open_by_severity"]
    return Value(r["open"], series=[(str(s.label), sev.get(s.value, 0)) for s in Severity],
                 rows=[{"status": str(NonConformity.Status(k).label), "count": v}
                       for k, v in sorted(r["open_by_status"].items())])


def _created(*, entity_id, start, end) -> Value:
    qs = NonConformity.objects.filter(entity_id=entity_id, detected_on__gte=start, detected_on__lte=end)
    by_source = {r["source"]: r["n"] for r in qs.values("source").annotate(n=Count("pk"))}
    return Value(qs.count(), series=[(str(s.label), by_source.get(s.value, 0)) for s in NonConformity.Source])


def _overdue(*, entity_id, start, end) -> Value:
    today = timezone.localdate()
    qs = Action.objects.filter(entity_id=entity_id, status__in=Action.OPEN, due_on__lt=today).select_related("owner")
    return Value(qs.count(), rows=[{"number": a.number, "title": a.title,
                                    "owner": a.owner.get_full_name() or a.owner.username,
                                    "due_on": a.due_on.isoformat(), "late_days": (today - a.due_on).days}
                                   for a in qs.order_by("due_on")[:50]])


def _effectiveness(*, entity_id, start, end) -> Value:
    return Value(report_actions(entity_id, start, end)["effectiveness"])


def _closure(*, entity_id, start, end) -> Value:
    return Value(report_ncs(entity_id, start, end)["avg_closure_days"])


def _objectives(*, entity_id, start, end) -> Value:
    rows = report_objectives(entity_id)
    measured = [r for r in rows if r["achieved"] is not None]
    rate = round(sum(1 for r in measured if r["achieved"]) / len(measured) * 100, 1) if measured else None
    return Value(rate, rows=rows)


def _complaints(*, entity_id, start, end) -> Value:
    qs = NonConformity.objects.filter(entity_id=entity_id, source=NonConformity.Source.CUSTOMER,
                                      detected_on__gte=start, detected_on__lte=end)
    days = [start + dt.timedelta(days=i) for i in range((end - start).days + 1)]
    per = {r["detected_on"]: r["n"] for r in qs.values("detected_on").annotate(n=Count("pk"))}
    return Value(qs.count(), series=[(d.isoformat(), per.get(d, 0)) for d in days])


def install() -> None:
    R = perms.REPORT
    for ind in (
        Indicator("quality.open_nonconformities", "quality", _("Open non-conformities"), R, _open_ncs,
                  direction="down", shapes=("kpi", "trend", "bar", "line", "table"), stock=True),
        Indicator("quality.nonconformities_declared", "quality", _("Non-conformities declared"), R, _created,
                  direction="down", shapes=("kpi", "trend", "bar")),
        Indicator("quality.overdue_actions", "quality", _("Overdue quality actions"), R, _overdue, direction="down",
                  shapes=("kpi", "trend", "line", "table"), stock=True),
        Indicator("quality.action_effectiveness", "quality", _("Effective actions"), R, _effectiveness,
                  unit="percent"),
        Indicator("quality.avg_closure_days", "quality", _("Average time to close a non-conformity"), R, _closure,
                  unit="days", direction="down"),
        Indicator("quality.objectives_achieved", "quality", _("Quality objectives achieved"), R, _objectives,
                  unit="percent", shapes=("kpi", "trend", "table"), stock=True),
        Indicator("quality.complaints", "quality", _("Customer complaints"), R, _complaints, direction="down",
                  domain="customers", shapes=("kpi", "trend", "bar", "line")),
    ):
        register(ind)
