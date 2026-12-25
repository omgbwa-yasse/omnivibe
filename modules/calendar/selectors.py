"""Reads of module 10: visibility (H2, RG13), conflicts (RG07), due reminders (RG12), reports R01–R02."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from django.db.models import Count, Prefetch, Q, QuerySet
from django.utils import timezone

from omni.core.activation import is_enabled
from omni.core.models import Assignment
from omni.core.permissions import has_perm, permissions_in

from . import permissions as perms
from .models import Calendar, Event, EventParticipant, Reminder

S = Event.Status
R = EventParticipant.Response


def member_unit_ids(user, entity_id: int) -> set[int]:
    """Units where the user holds an active assignment today."""
    today = timezone.localdate()
    return set(Assignment.objects.filter(user_id=user.pk, position__unit__entity_id=entity_id, starts_on__lte=today)
               .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today))
               .values_list("position__unit_id", flat=True))


def visible_calendars(user, entity_id: int, *, include_inactive: bool = False) -> QuerySet[Calendar]:
    """H2 — own personal calendar; shared calendars (view_event): entity-wide ones and those of my units."""
    qs = Calendar.objects.filter(entity_id=entity_id).select_related("owner_user", "owner_unit")
    if not include_inactive:
        qs = qs.filter(is_active=True)
    if user.is_superuser:
        return qs
    if not is_enabled("calendar", entity_id):
        return Calendar.objects.none()           # module 3: switched off
    own = Q(kind=Calendar.Kind.PERSONAL, owner_user_id=user.pk)
    if not permissions_in(user, entity_id, [perms.VIEW]):
        return qs.filter(own)
    units = member_unit_ids(user, entity_id)
    managed = [c.owner_unit_id for c in qs.filter(kind=Calendar.Kind.UNIT)
               if has_perm(user, perms.MANAGE, entity_id=entity_id, unit_id=c.owner_unit_id)]
    return qs.filter(own | Q(visibility=Calendar.Visibility.ENTITY) | Q(owner_unit_id__in=units)
                     | Q(owner_unit_id__in=managed))


def visible_events(user, entity_id: int) -> QuerySet[Event]:
    """Events of visible calendars, plus those I organize or am invited to."""
    cal_ids = visible_calendars(user, entity_id, include_inactive=True).values("pk")
    if not is_enabled("calendar", entity_id):
        return Event.objects.none()
    mine = Q(organizer_id=user.pk) | Q(participants__user_id=user.pk)
    return (Event.objects.filter(entity_id=entity_id).filter(Q(calendar_id__in=cal_ids) | mine).distinct()
            .select_related("calendar", "category", "organizer")
            .prefetch_related(Prefetch("participants", queryset=EventParticipant.objects.select_related("user"))))


def in_range(qs: QuerySet[Event], start: dt.datetime, end: dt.datetime) -> QuerySet[Event]:
    return qs.filter(start__lt=end, end__gt=start)


def filter_events(qs: QuerySet[Event], params, user) -> QuerySet[Event]:
    """F07.5 filters: calendars, category, status, invited, cancelled, search."""
    if cals := params.get("calendars"):
        qs = qs.filter(calendar_id__in=[c for c in str(cals).split(",") if c])
    if cat := params.get("category"):
        qs = qs.filter(category_id=cat)
    if params.get("invited") in {"1", "true"}:
        qs = qs.filter(participants__user_id=user.pk)
    if params.get("cancelled") not in {"1", "true"}:
        qs = qs.exclude(status=S.CANCELLED)
    if q := (params.get("q") or "").strip():
        qs = qs.filter(Q(title__icontains=q) | Q(location__icontains=q))
    return qs


def can_see_detail(user, ev: Event) -> bool:
    """RG13 — private events: organizer, participants, view_private."""
    if ev.visibility == Event.Visibility.PUBLIC or ev.organizer_id == user.pk or user.is_superuser:
        return True
    if any(p.user_id == user.pk for p in ev.participants.all()):
        return True
    return has_perm(user, perms.VIEW_PRIVATE, entity_id=ev.entity_id)


@dataclass(frozen=True)
class Conflict:
    user_id: int
    event: Event


def conflicts(*, entity_id: int, start: dt.datetime, end: dt.datetime, user_ids: set[int],
              exclude_event_id=None) -> list[Conflict]:
    """RG07 — non-cancelled events overlapping [start, end) for these people (declined ones excluded)."""
    if not user_ids:
        return []
    base = Event.objects.filter(entity_id=entity_id, start__lt=end, end__gt=start).exclude(status=S.CANCELLED)
    if exclude_event_id:
        base = base.exclude(pk=exclude_event_id)
    base = base.select_related("calendar", "category").prefetch_related("participants")
    out: list[Conflict] = []
    for ev in base.filter(Q(organizer_id__in=user_ids) | Q(participants__user_id__in=user_ids)).distinct():
        involved = {ev.organizer_id} | {p.user_id for p in ev.participants.all()
                                        if p.user_id and p.response != R.DECLINED}
        out.extend(Conflict(u, ev) for u in sorted(involved & user_ids))
    return out


def due_reminders(user, *, now: dt.datetime | None = None) -> list[Reminder]:
    """RG12 — start − delay ≤ now < end, event not cancelled, reminder not acknowledged.

    The database narrows to events starting within the longest delay (2 days); the exact delay is
    applied in Python so the query stays portable (SQLite and PostgreSQL).
    """
    now = now or timezone.now()
    window = (Reminder.objects.filter(user=user, acknowledged_at__isnull=True, event__end__gt=now,
                                      event__start__lte=now + dt.timedelta(days=2))
              .exclude(event__status=S.CANCELLED).select_related("event", "event__calendar")
              .order_by("event__start"))
    return [r for r in window if r.event.start - dt.timedelta(minutes=r.minutes_before) <= now]


def allowed_actions(user, ev: Event) -> list[str]:
    from .services.calendar import can_cancel, can_edit
    if ev.status == S.CANCELLED:
        return []
    now = timezone.now()
    actions: list[str] = []
    if can_edit(user, ev):
        actions.append("update")
        if ev.status == S.TENTATIVE and ev.start > now:
            actions.append("confirm")
    if can_cancel(user, ev):
        actions.append("cancel")
    if ev.start > now and any(p.user_id == user.pk for p in ev.participants.all()):
        actions.append("answer")
    return actions


# ── Reports (2.6) ────────────────────────────────────────────────────────────────────────────
def report_activity(entity_id: int, start: dt.datetime, end: dt.datetime) -> list[dict]:
    """R01 — per calendar: events, planned hours (non cancelled), cancellations and rate."""
    rows: dict = {}
    for ev in Event.objects.filter(entity_id=entity_id, start__lt=end, end__gt=start).select_related("calendar"):
        r = rows.setdefault(ev.calendar_id, {"calendar": ev.calendar.name, "events": 0, "hours": 0.0, "cancelled": 0})
        r["events"] += 1
        if ev.status == S.CANCELLED:
            r["cancelled"] += 1
        else:
            r["hours"] += (ev.end - ev.start).total_seconds() / 3600
    for r in rows.values():
        r["hours"] = round(r["hours"], 2)
        r["cancel_rate"] = round(r["cancelled"] / r["events"], 3) if r["events"] else 0.0
    return sorted(rows.values(), key=lambda r: r["calendar"])


def report_answers(entity_id: int, start: dt.datetime, end: dt.datetime) -> dict:
    """R02 — invitations sent, answered, accepted, average answer delay (hours)."""
    qs = EventParticipant.objects.filter(event__entity_id=entity_id, event__start__lt=end, event__end__gt=start,
                                         user__isnull=False)
    agg = qs.aggregate(sent=Count("pk"), answered=Count("pk", filter=~Q(response=R.INVITED)),
                       accepted=Count("pk", filter=Q(response=R.ACCEPTED)))
    delays = [(p.answered_at - p.event.created_at).total_seconds() / 3600
              for p in qs.filter(answered_at__isnull=False).select_related("event") if p.answered_at]
    sent = agg["sent"] or 0
    return {**agg, "answer_rate": round(agg["answered"] / sent, 3) if sent else 0.0,
            "accept_rate": round(agg["accepted"] / sent, 3) if sent else 0.0,
            "avg_answer_hours": round(sum(delays) / len(delays), 1) if delays else None}
