"""Reads of module 77: visibility (RG08), allowed actions (docs/05-etats.md), planning, reports R01–R04."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db.models import Count, Q, QuerySet, Sum
from django.utils import timezone

from omni.core.permissions import filter_queryset, has_perm

from . import permissions as perms
from .models import Intervention, InterventionPart, Technician, Visit

S = Intervention.Status


def visible_interventions(user) -> QuerySet[Intervention]:
    """RG08 — view/dispatch (entity or the technician's unit), plus the technician and the requester."""
    qs = Intervention.objects.select_related("customer", "site", "type", "technician", "requester")
    if not user.is_authenticated:
        return qs.none()
    scoped = filter_queryset(qs, user, perms.VIEW, unit_field="unit_id") | \
        filter_queryset(qs, user, perms.DISPATCH, unit_field="unit_id")
    return qs.filter(Q(pk__in=scoped.values("pk")) | Q(technician_id=user.pk) | Q(requester_id=user.pk))


def dispatches(user, i: Intervention) -> bool:
    return has_perm(user, perms.DISPATCH, entity_id=i.entity_id, unit_id=i.unit_id)


def is_technician(user, i: Intervention) -> bool:
    return i.technician_id == user.pk and has_perm(user, perms.EXECUTE, entity_id=i.entity_id, unit_id=i.unit_id)


def sees_personal(user, i: Intervention) -> bool:
    """RG10 — phone, address, access notes, GPS and signature: the people doing or organising the work."""
    return i.technician_id == user.pk or dispatches(user, i) or \
        has_perm(user, perms.VIEW, entity_id=i.entity_id, unit_id=i.unit_id)


def allowed_actions(user, i: Intervention) -> list[str]:
    out: list[str] = []
    disp, tech = dispatches(user, i), is_technician(user, i)
    if disp and i.status in (S.REQUESTED, S.SCHEDULED):
        out.append("schedule")
    if tech and i.status == S.SCHEDULED:
        out.append("start_travel")
    if tech and i.status in (S.SCHEDULED, S.TRAVELLING):
        out.append("arrive")
    if tech and i.status == S.ON_SITE:
        out.append("complete")
    if (tech or disp) and i.status in Intervention.ACTIVE:
        out.append("fail_visit")
    if disp and i.status == S.DONE:
        out.append("validate")
    if disp and i.status in Intervention.OPEN:
        out.append("cancel")
    return out


def technicians(entity_id: int, *, active: bool = True) -> QuerySet[Technician]:
    qs = Technician.objects.filter(entity_id=entity_id).select_related("user", "unit")
    return qs.filter(is_active=True) if active else qs


def busy(technician_id: int, start: dt.datetime, end: dt.datetime, *, exclude=None) -> QuerySet[Intervention]:
    """RG02 — interventions of the technician whose slot overlaps [start, end)."""
    qs = Intervention.objects.filter(technician_id=technician_id, status__in=Intervention.ACTIVE,
                                     scheduled_start__lt=end, scheduled_end__gt=start)
    return qs.exclude(pk=exclude) if exclude else qs


def day_bounds(day: dt.date) -> tuple[dt.datetime, dt.datetime]:
    start = timezone.make_aware(dt.datetime.combine(day, dt.time.min))
    return start, start + dt.timedelta(days=1)


def planning(user, entity_id: int, day: dt.date) -> dict:
    """F11 — one row per active technician with the day's slots, plus the queue of unscheduled requests."""
    start, end = day_bounds(day)
    qs = visible_interventions(user).filter(entity_id=entity_id)
    slots = qs.filter(scheduled_start__lt=end, scheduled_end__gt=start).exclude(status=S.CANCELLED)
    queue = sorted(qs.filter(status=S.REQUESTED),
                   key=lambda i: (Intervention.PRIORITY_RANK[i.priority], i.wanted_by or dt.date.max, i.created_at))
    by_tech: dict[int, list[Intervention]] = {}
    for i in slots.order_by("scheduled_start"):
        by_tech.setdefault(i.technician_id, []).append(i)
    return {"technicians": list(technicians(entity_id)), "slots": by_tech, "queue": queue}


def my_day(user, day: dt.date) -> QuerySet[Intervention]:
    start, end = day_bounds(day)
    return Intervention.objects.filter(technician_id=user.pk, scheduled_start__lt=end, scheduled_end__gt=start) \
        .exclude(status=S.CANCELLED).select_related("customer", "site", "type").order_by("scheduled_start")


def _period(entity_id: int, start: dt.date, end: dt.date) -> QuerySet[Intervention]:
    return Intervention.objects.filter(entity_id=entity_id, finished_at__date__gte=start, finished_at__date__lte=end)


def _avg(values: list[int | None]) -> float | None:
    vals = [v for v in values if v is not None]
    return round(sum(vals) / len(vals), 1) if vals else None


def report_activity(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R01."""
    base = Intervention.objects.filter(entity_id=entity_id)
    done = _period(entity_id, start, end)
    return {
        "requested": base.filter(created_at__date__gte=start, created_at__date__lte=end).count(),
        "open": base.filter(status__in=Intervention.OPEN).count(),
        "unscheduled": base.filter(status=S.REQUESTED).count(),
        "done": done.count(),
        "closed": base.filter(closed_at__date__gte=start, closed_at__date__lte=end).count(),
        "by_type": [{"type": r["type__code"], "count": r["n"]}
                    for r in done.values("type__code").annotate(n=Count("pk")).order_by("-n")],
        "by_technician": [{"technician_id": r["technician_id"], "name": f"{r['technician__first_name']} "
                           f"{r['technician__last_name']}".strip() or r["technician__username"], "count": r["n"]}
                          for r in done.values("technician_id", "technician__first_name", "technician__last_name",
                                               "technician__username").annotate(n=Count("pk")).order_by("-n")],
    }


def report_service(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R02 — first-time fix (no failed visit), on time (arrival before the end of the slot), lead time."""
    done = list(_period(entity_id, start, end).annotate(
        failed=Count("visits", filter=Q(visits__outcome=Visit.Outcome.FAILED))))
    n = len(done)
    on_time = [i for i in done if i.arrived_at and i.scheduled_end]
    lead = [(i.finished_at - i.created_at).total_seconds() / 3600 for i in done]
    return {
        "done": n,
        "first_time_fix": round(sum(1 for i in done if not i.failed) / n * 100, 1) if n else None,
        "on_time": round(sum(1 for i in on_time if i.arrived_at <= i.scheduled_end) / len(on_time) * 100, 1)
        if on_time else None,
        "avg_lead_hours": round(sum(lead) / n, 1) if n else None,
        "failed_visits": Visit.objects.filter(intervention__entity_id=entity_id, outcome=Visit.Outcome.FAILED,
                                              at__date__gte=start, at__date__lte=end).count(),
        "far_arrivals": sum(1 for i in done if i.arrived_far),
    }


def report_times(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R03 — travel and work minutes (validated interventions carry them; others are derived)."""
    done = list(_period(entity_id, start, end).select_related("type", "technician"))
    rows: dict[str, dict] = {}
    for i in done:
        travel, work = minutes(i)
        row = rows.setdefault(i.type.code, {"type": i.type.label(), "travel": [], "work": []})
        row["travel"].append(travel)
        row["work"].append(work)
    return {"avg_travel": _avg([minutes(i)[0] for i in done]), "avg_work": _avg([minutes(i)[1] for i in done]),
            "by_type": [{"type": r["type"], "avg_travel": _avg(r["travel"]), "avg_work": _avg(r["work"]),
                         "count": len(r["work"])} for r in rows.values()]}


def report_parts(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R04."""
    qs = InterventionPart.objects.filter(intervention__in=_period(entity_id, start, end))
    rows = [{"label": r["label"], "quantity": r["q"], "cost": r["c"] or Decimal("0")}
            for r in qs.values("label").annotate(q=Sum("quantity"), c=Sum(_line_cost())).order_by("label")]
    return {"rows": rows, "total_cost": sum((r["cost"] for r in rows), Decimal("0"))}


def _line_cost():
    from django.db.models import DecimalField, ExpressionWrapper, F
    return ExpressionWrapper(F("quantity") * F("unit_cost"), output_field=DecimalField(max_digits=20, decimal_places=2))


def minutes(i: Intervention) -> tuple[int | None, int | None]:
    """Travel = departure → arrival; work = arrival → end. Stored values (set at validation) win."""
    travel = i.travel_minutes
    if travel is None and i.travel_started_at and i.arrived_at:
        travel = int((i.arrived_at - i.travel_started_at).total_seconds() // 60)
    work = i.work_minutes
    if work is None and i.arrived_at and i.finished_at:
        work = int((i.finished_at - i.arrived_at).total_seconds() // 60)
    return travel, work
