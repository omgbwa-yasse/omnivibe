"""Indicators published by module 118 for dashboards (module 37, omni/indicators.py)."""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _

from omni.indicators import Indicator, Value, register

from . import permissions as perms
from .models import Audit, Finding
from .selectors import report_actions, report_findings, report_plan


def _open(*, entity_id, start, end) -> Value:
    qs = Audit.objects.filter(entity_id=entity_id, status__in=Audit.ACTIVE)
    return Value(qs.count(), series=[(str(Audit.Status(s).label), qs.filter(status=s).count()) for s in Audit.ACTIVE])


def _plan(*, entity_id, start, end) -> Value:
    return Value(report_plan(entity_id, end.year)["completion"])


def _open_actions(*, entity_id, start, end) -> Value:
    return Value(report_actions(entity_id)["open"])


def _overdue(*, entity_id, start, end) -> Value:
    return Value(report_actions(entity_id)["overdue"])


def _major(*, entity_id, start, end) -> Value:
    r = report_findings(entity_id, start, end)
    return Value(r["by_severity"].get(Finding.Severity.MAJOR, 0),
                 series=[(str(Finding.Severity(k).label), v) for k, v in r["by_severity"].items()])


def _on_time(*, entity_id, start, end) -> Value:
    return Value(report_actions(entity_id, start, end)["on_time_rate"])


def install() -> None:
    R = perms.REPORT
    for ind in (
        Indicator("internal_audit.open_audits", "internal_audit", _("Audits in progress"), R, _open,
                  shapes=("kpi", "trend", "bar"), stock=True),
        Indicator("internal_audit.plan_completion", "internal_audit", _("Audit plan completion"), R, _plan,
                  unit="percent"),
        Indicator("internal_audit.open_actions", "internal_audit", _("Open audit actions"), R, _open_actions,
                  direction="down", stock=True),
        Indicator("internal_audit.overdue_actions", "internal_audit", _("Overdue audit actions"), R, _overdue,
                  direction="down", stock=True),
        Indicator("internal_audit.major_findings", "internal_audit", _("Major audit findings"), R, _major,
                  direction="down", shapes=("kpi", "trend", "bar")),
        Indicator("internal_audit.actions_on_time", "internal_audit", _("Audit actions implemented on time"), R,
                  _on_time, unit="percent"),
    ):
        register(ind)
