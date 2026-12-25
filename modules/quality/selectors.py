"""Reads of module 38: visibility (RG09), allowed actions (docs/05-etats.md), reports R01–R04."""
from __future__ import annotations

import datetime as dt

from django.db.models import Count, Q, QuerySet
from django.utils import timezone

from omni.core.permissions import filter_queryset, has_perm

from . import permissions as perms
from .models import Action, NonConformity, ObjectiveMeasurement, Process, QualityObjective

NC = NonConformity.Status
AS = Action.Status


def visible_ncs(user) -> QuerySet[NonConformity]:
    """RG09 — view or manage right (entity, or unit of the process), plus reporter, owners and process owner."""
    qs = NonConformity.objects.select_related("category", "process", "reporter", "owner")
    if not user.is_authenticated:
        return qs.none()
    scoped = filter_queryset(qs, user, perms.VIEW, unit_field="process__unit_id") | \
        filter_queryset(qs, user, perms.MANAGE, unit_field="process__unit_id")
    return qs.filter(Q(pk__in=scoped.values("pk")) | Q(reporter_id=user.pk) | Q(owner_id=user.pk)
                     | Q(process__owner_id=user.pk) | Q(actions__owner_id=user.pk)).distinct()


def visible_actions(user) -> QuerySet[Action]:
    qs = Action.objects.select_related("nonconformity", "process", "owner", "verified_by")
    if not user.is_authenticated:
        return qs.none()
    scoped = filter_queryset(qs, user, perms.VIEW, unit_field="process__unit_id") | \
        filter_queryset(qs, user, perms.MANAGE, unit_field="process__unit_id") | \
        filter_queryset(qs, user, perms.VERIFY)
    return qs.filter(Q(pk__in=scoped.values("pk")) | Q(owner_id=user.pk) | Q(process__owner_id=user.pk)
                     | Q(nonconformity__in=visible_ncs(user))).distinct()


def visible_processes(user) -> QuerySet[Process]:
    qs = Process.objects.select_related("owner", "unit")
    if not user.is_authenticated:
        return qs.none()
    return qs.filter(Q(pk__in=filter_queryset(qs, user, perms.DECLARE).values("pk")) | Q(owner_id=user.pk))


def _unit(nc: NonConformity) -> int | None:
    return nc.process.unit_id if nc.process_id else None


def manages(user, nc: NonConformity) -> bool:
    return has_perm(user, perms.MANAGE, entity_id=nc.entity_id, unit_id=_unit(nc))


def handles(user, nc: NonConformity) -> bool:
    """Owner of the NC, owner of its process, or handle/manage right."""
    if user.pk in (nc.owner_id, nc.process.owner_id if nc.process_id else None):
        return True
    return manages(user, nc) or has_perm(user, perms.HANDLE, entity_id=nc.entity_id, unit_id=_unit(nc))


def nc_allowed_actions(user, nc: NonConformity) -> list[str]:
    if not nc.is_open:
        return []
    out = []
    if handles(user, nc):
        if nc.status == NC.DECLARED:
            out.append("start_analysis")
        if nc.status in (NC.DECLARED, NC.ANALYSIS):
            out.append("analyse")
        out.append("add_action")
    if manages(user, nc):
        if nc.status in (NC.DECLARED, NC.ANALYSIS) and nc.severity == "minor":
            out.append("close_minor")
        out.append("cancel")
    return out


def action_allowed_actions(user, a: Action) -> list[str]:
    out = []
    mine = a.owner_id == user.pk
    nc = a.nonconformity
    boss = (handles(user, nc) if nc else has_perm(user, perms.MANAGE, entity_id=a.entity_id))
    if a.status == AS.PLANNED and (mine or boss):
        out.append("start")
    if a.status in Action.OPEN and (mine or boss):
        out.append("complete")
    if a.status == AS.DONE and not mine and has_perm(user, perms.VERIFY, entity_id=a.entity_id):
        out.append("verify")                                   # RG04
    if a.status in Action.OPEN and boss:
        out.append("cancel")
    return out


# ── Reports ──────────────────────────────────────────────────────────────────────────────
def report_ncs(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R01."""
    qs = NonConformity.objects.filter(entity_id=entity_id)
    open_qs = qs.filter(status__in=NonConformity.OPEN)
    period = qs.filter(detected_on__gte=start, detected_on__lte=end)
    closed = qs.filter(status=NC.CLOSED, closed_at__date__gte=start, closed_at__date__lte=end)
    days = [(c.closed_at.date() - c.detected_on).days for c in closed.only("closed_at", "detected_on")]

    def by(q, field):
        return {r[field]: r["n"] for r in q.values(field).annotate(n=Count("pk"))}
    return {"open": open_qs.count(), "open_by_status": by(open_qs, "status"),
            "open_by_severity": by(open_qs, "severity"), "created": period.count(),
            "created_by_source": by(period, "source"), "closed": len(days),
            "avg_closure_days": round(sum(days) / len(days), 1) if days else None,
            "cost": str(sum((c or 0) for c in period.values_list("cost", flat=True)))}


def report_actions(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R02."""
    today = timezone.localdate()
    qs = Action.objects.filter(entity_id=entity_id)
    verified = qs.filter(status=AS.VERIFIED, verified_at__date__gte=start, verified_at__date__lte=end)
    n = verified.count()
    eff = verified.filter(effective=True).count()
    return {"open": qs.filter(status__in=Action.OPEN).count(),
            "overdue": qs.filter(status__in=Action.OPEN, due_on__lt=today).count(),
            "to_verify": qs.filter(status=AS.DONE).count(),
            "done": qs.filter(done_at__date__gte=start, done_at__date__lte=end).count(),
            "verified": n, "effective": eff, "effectiveness": round(eff / n * 100, 1) if n else None}


def last_measurement(o: QualityObjective) -> ObjectiveMeasurement | None:
    return o.measurements.order_by("-period_end").first()


def report_objectives(entity_id: int) -> list[dict]:
    """R03."""
    rows = []
    for o in QualityObjective.objects.filter(entity_id=entity_id, is_active=True).select_related("process"):
        m = last_measurement(o)
        rows.append({"id": str(o.id), "process": o.process.code, "objective": o.title, "target": str(o.target),
                     "direction": o.direction, "unit": o.unit_label, "value": str(m.value) if m else None,
                     "period_end": m.period_end.isoformat() if m else None,
                     "achieved": o.achieved(m.value) if m else None})
    return rows


def report_complaints(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R04."""
    qs = NonConformity.objects.filter(entity_id=entity_id, source=NonConformity.Source.CUSTOMER,
                                      detected_on__gte=start, detected_on__lte=end)
    closed = [(c.closed_at.date() - c.detected_on).days for c in qs.filter(status=NC.CLOSED)]
    return {"received": qs.count(), "open": qs.filter(status__in=NonConformity.OPEN).count(),
            "closed": len(closed), "avg_days": round(sum(closed) / len(closed), 1) if closed else None}
