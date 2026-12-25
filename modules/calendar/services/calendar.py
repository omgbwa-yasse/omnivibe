"""Business rules of module 10 (docs/02-fonctionnalites.md, docs/05-etats.md).

One function per activity or transition; views and add-ons never change a calendar, an event,
an invitation or a reminder without going through here.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.activation import ensure_enabled
from omni.core.errors import InvalidTransition
from omni.core.models import Unit
from omni.core.permissions import PermissionDenied, ensure_perm, entity_members, has_perm, permissions_in

from .. import events
from .. import permissions as perms
from ..models import Calendar, Event, EventCategory, EventParticipant, Reminder
from ..selectors import conflicts, member_unit_ids
from ..settings import default_reminders, setting

S = Event.Status
R = EventParticipant.Response
C = Calendar.Kind

DEFAULT_CATEGORIES = [  # 3.2 — code, fr, en, colour, counts as unavailable
    ("meeting", "Réunion", "Meeting", "#2563eb", False),
    ("appointment", "Rendez-vous", "Appointment", "#0891b2", False),
    ("travel", "Déplacement / mission", "Travel / mission", "#7c3aed", True),
    ("training", "Formation", "Training", "#16a34a", False),
    ("absence", "Absence / congé", "Absence / leave", "#dc2626", True),
    ("ceremony", "Cérémonie officielle", "Official ceremony", "#d97706", False),
]
EVENT_FIELDS = {"title", "description", "location", "category_id", "start", "end", "all_day", "visibility",
                "calendar_id"}
AFTER_END_FIELDS = {"description", "category_id"}     # RG10
MAX_REMINDERS = 5


def _actor(actor):
    return actor if getattr(actor, "is_authenticated", False) else None


def install_default_categories(entity_id: int) -> None:
    """3.2 — the delivered values; existing codes are left untouched."""
    for order, (code, fr, en, color, busy) in enumerate(DEFAULT_CATEGORIES):
        EventCategory.objects.get_or_create(entity_id=entity_id, code=code, defaults={
            "labels": {"fr": fr, "en": en}, "color": color, "counts_as_busy": busy, "order": order})


# ── F01 calendars (A14, A15) ───────────────────────────────────────────────────────────────
def ensure_personal_calendar(*, user, entity_id: int) -> Calendar:
    """RG01 — one personal calendar per person and entity, created on first use."""
    ensure_enabled("calendar", entity_id)  # module 3
    cal = Calendar.objects.filter(entity_id=entity_id, kind=C.PERSONAL, owner_user=user).first()
    if cal:
        return cal
    with transaction.atomic():
        cal, created = Calendar.objects.get_or_create(
            entity_id=entity_id, kind=C.PERSONAL, owner_user=user,
            defaults={"name": user.get_full_name() or user.get_username(), "visibility": Calendar.Visibility.ENTITY,
                      "created_by": user, "updated_by": user})
        if created:
            events.emit(events.CALENDAR_CREATED, calendar_id=str(cal.id), entity_id=entity_id, kind=cal.kind)
    return cal


@transaction.atomic
def create_calendar(*, actor, entity_id: int, kind: str, name: str, color: str = "#2563eb",
                    visibility: str | None = None, unit_id: int | None = None) -> Calendar:
    """F01 / A14 — a unit or entity calendar (personal ones are automatic). RG02."""
    ensure_enabled("calendar", entity_id)  # module 3
    if kind not in (C.UNIT, C.ENTITY):
        raise ValidationError({"kind": [_("Choose a unit or entity calendar.")]})
    unit = None
    if kind == C.UNIT:
        unit = Unit.objects.filter(pk=unit_id, entity_id=entity_id).first() if unit_id else None
        if unit is None:
            raise ValidationError({"unit": [_("Choose a unit of this entity.")]})
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id, unit_id=unit.id if unit else None)
    if kind == C.ENTITY and Calendar.objects.filter(entity_id=entity_id, kind=C.ENTITY).exists():
        raise ValidationError({"kind": [_("The entity already has a calendar.")]})
    cal = Calendar(entity_id=entity_id, kind=kind, owner_unit=unit, name=(name or "").strip(), color=color,
                   visibility=visibility or (Calendar.Visibility.MEMBERS if unit else Calendar.Visibility.ENTITY),
                   created_by=_actor(actor), updated_by=_actor(actor))
    cal.full_clean()
    cal.save()
    audit.log(actor=actor, action=events.CALENDAR_CREATED, obj=cal, data={"kind": kind, "name": cal.name})
    events.emit(events.CALENDAR_CREATED, calendar_id=str(cal.id), entity_id=entity_id, kind=kind)
    return cal


def _ensure_manage(actor, cal: Calendar) -> None:
    if cal.kind == C.PERSONAL:
        if cal.owner_user_id != getattr(actor, "pk", None):
            raise PermissionDenied(perms.MANAGE)
        return
    ensure_perm(actor, perms.MANAGE, entity_id=cal.entity_id, unit_id=cal.owner_unit_id)


@transaction.atomic
def update_calendar(*, actor, calendar: Calendar, **changes: Any) -> Calendar:
    """A15 — name, colour, visibility; kind and owner are locked."""
    ensure_enabled("calendar", calendar.entity_id)  # module 3
    _ensure_manage(actor, calendar)
    unknown = set(changes) - {"name", "color", "visibility"}
    if unknown:
        raise ValidationError({f: [_("This field cannot be changed.")] for f in sorted(unknown)})
    before = {k: getattr(calendar, k) for k in changes}
    for k, v in changes.items():
        setattr(calendar, k, v.strip() if isinstance(v, str) else v)
    calendar.full_clean()
    calendar.updated_by = _actor(actor)
    calendar.save()
    audit.log(actor=actor, action="calendar.calendar_updated", obj=calendar,
              data={k: [before[k], getattr(calendar, k)] for k in changes if before[k] != getattr(calendar, k)})
    return calendar


@transaction.atomic
def set_calendar_active(*, actor, calendar: Calendar, active: bool) -> Calendar:
    """A15 — deactivate (RG03: no upcoming event; never a personal calendar) or reactivate."""
    ensure_enabled("calendar", calendar.entity_id)  # module 3
    _ensure_manage(actor, calendar)
    if calendar.kind == C.PERSONAL:
        raise InvalidTransition("active", "deactivate")
    if not active and calendar.events.exclude(status=S.CANCELLED).filter(end__gt=timezone.now()).exists():
        raise ValidationError({"__all__": [_("Move or cancel the upcoming events first.")]})
    calendar.is_active = active
    calendar.updated_by = _actor(actor)
    calendar.save(update_fields=["is_active", "updated_by", "updated_at"])
    audit.log(actor=actor, action="calendar.calendar_" + ("reactivated" if active else "deactivated"), obj=calendar)
    return calendar


# ── Helpers ────────────────────────────────────────────────────────────────────────────────
def can_write(user, cal: Calendar) -> bool:
    """RG04 — who may put events in a calendar."""
    if not cal.is_active:
        return False
    if cal.kind == C.PERSONAL:
        return cal.owner_user_id == user.pk
    if cal.kind == C.UNIT:
        return (has_perm(user, perms.MANAGE, entity_id=cal.entity_id, unit_id=cal.owner_unit_id)
                or (cal.owner_unit_id in member_unit_ids(user, cal.entity_id)
                    and has_perm(user, perms.ADD, entity_id=cal.entity_id, unit_id=cal.owner_unit_id)))
    return has_perm(user, perms.MANAGE, entity_id=cal.entity_id) or has_perm(user, perms.ADD, entity_id=cal.entity_id)


def _event_units(ev: Event) -> list[int | None]:
    """Units an event belongs to, for unit-scoped rights: the unit of its calendar, or the organizer's units."""
    if ev.calendar.owner_unit_id:
        return [ev.calendar.owner_unit_id]
    return [None, *sorted(member_unit_ids(ev.organizer, ev.entity_id))]


def _may(user, perm: str, ev: Event) -> bool:
    return ev.organizer_id == user.pk or any(has_perm(user, perm, entity_id=ev.entity_id, unit_id=u)
                                             for u in _event_units(ev))


def can_edit(user, ev: Event) -> bool:
    return _may(user, perms.CHANGE, ev)


def can_cancel(user, ev: Event) -> bool:
    return _may(user, perms.CANCEL, ev)


def _check_dates(ev: Event) -> None:
    """RG05, RG06."""
    if ev.start is None or ev.end is None:
        raise ValidationError({"start": [_("Enter the start and the end.")]})
    if ev.end <= ev.start:
        raise ValidationError({"end": [_("The end must be after the start.")]})
    days = int(setting("event.max_duration_days", ev.entity_id))
    if ev.end - ev.start > dt.timedelta(days=days):
        raise ValidationError({"end": [_("An event cannot last more than %(n)s days.") % {"n": days}]})


def _check_category(ev: Event) -> None:
    if ev.category_id and not EventCategory.objects.filter(pk=ev.category_id, entity_id=ev.entity_id,
                                                           is_active=True).exists():
        raise ValidationError({"category": [_("Choose an active category of this entity.")]})


def _check_conflicts(ev: Event, user_ids: set[int]) -> None:
    """RG07 — with P08 = block, an overlap refuses the save."""
    if setting("conflicts.policy", ev.entity_id) != "block" or ev.status == S.CANCELLED:
        return
    found = conflicts(entity_id=ev.entity_id, start=ev.start, end=ev.end, user_ids=user_ids,
                      exclude_event_id=ev.pk if not ev._state.adding else None)
    if found:
        raise ValidationError({"start": [_("This slot overlaps %(n)s other event(s).") % {"n": len(found)}]})


def _participants(entity_id: int, user_ids: list[int], externals: list[dict], organizer_id: int) -> tuple:
    """RG14 + active accounts of the entity; externals need a name."""
    ids = list(dict.fromkeys(int(u) for u in user_ids if int(u) != organizer_id))
    members = set(entity_members(entity_id).filter(pk__in=ids).values_list("pk", flat=True))
    unknown = [i for i in ids if i not in members]
    if unknown:
        raise ValidationError({"participants": [_("Invite active people of this entity only.")]})
    clean_ext = []
    for x in externals:
        name = str(x.get("name") or "").strip()[:120]
        email = str(x.get("email") or "").strip()[:254]
        if not name:
            raise ValidationError({"externals": [_("Give each external participant a name.")]})
        clean_ext.append((name, email))
    limit = int(setting("event.max_participants", entity_id))
    if len(ids) + len(clean_ext) > limit:
        raise ValidationError({"participants": [_("At most %(n)s participants.") % {"n": limit}]})
    return ids, clean_ext


def _set_reminders(ev: Event, user, minutes: list[int] | None) -> None:
    allowed = {int(m) for m in [0, 5, 10, 15, 30, 60, 120, 1440, 2880]}
    wanted = sorted({int(m) for m in (default_reminders(ev.entity_id, user) if minutes is None else minutes)})
    if len(wanted) > MAX_REMINDERS or set(wanted) - allowed:
        raise ValidationError({"reminders": [_("Choose at most 5 reminders among the proposed delays.")]})
    Reminder.objects.filter(event=ev, user=user).exclude(minutes_before__in=wanted).delete()
    for m in wanted:
        Reminder.objects.get_or_create(event=ev, user=user, minutes_before=m)


def _locked(ev: Event) -> Event:
    return Event.objects.select_for_update().select_related("calendar").get(pk=ev.pk)


# ── F02 create (A01–A04) ───────────────────────────────────────────────────────────────────
@transaction.atomic
def create_event(*, actor, entity_id: int, title: str, start: dt.datetime, end: dt.datetime,
                 calendar_id: Any = None, all_day: bool = False, location: str = "", description: str = "",
                 category_id: int | None = None, visibility: str | None = None, tentative: bool = False,
                 participants: list[int] | None = None, externals: list[dict] | None = None,
                 reminders: list[int] | None = None) -> Event:
    """F02 / A01–A04 — RG04–RG07, RG11, RG14; invites (A03) in the same step."""
    ensure_enabled("calendar", entity_id)  # module 3
    if not permissions_in(actor, entity_id, [perms.ADD]):
        raise PermissionDenied(perms.ADD)
    cal = (Calendar.objects.filter(pk=calendar_id, entity_id=entity_id).first() if calendar_id
           else ensure_personal_calendar(user=actor, entity_id=entity_id))
    if cal is None:
        raise ValidationError({"calendar": [_("Choose a calendar of this entity.")]})
    if not can_write(actor, cal):
        raise PermissionDenied(perms.ADD)
    ev = Event(entity_id=entity_id, calendar=cal, title=(title or "").strip(), start=start, end=end, all_day=all_day,
               location=(location or "").strip(), description=description or "", category_id=category_id,
               visibility=visibility or setting("event.default_visibility", entity_id, actor),
               status=S.TENTATIVE if tentative else S.CONFIRMED, organizer=actor,
               created_by=actor, updated_by=actor)
    _check_dates(ev)
    _check_category(ev)
    ev.full_clean(exclude=["calendar"])
    ids, ext = _participants(entity_id, participants or [], externals or [], actor.pk)
    _check_conflicts(ev, {actor.pk, *ids})
    ev.save()
    EventParticipant.objects.bulk_create([EventParticipant(event=ev, user_id=i) for i in ids]
                                         + [EventParticipant(event=ev, external_name=n, external_email=e)
                                            for n, e in ext])
    _set_reminders(ev, actor, reminders)
    for uid in ids:                                    # participants get the default reminders (P02)
        _set_reminders(ev, get_user_model()(pk=uid), None)
    audit.log(actor=actor, action=events.EVENT_CREATED, obj=ev,
              data={"title": ev.title, "start": ev.start.isoformat(), "participants": len(ids) + len(ext)})
    events.emit(events.EVENT_CREATED, **events.payload(ev, actor))
    return ev


# ── F05 update (A08) ───────────────────────────────────────────────────────────────────────
@transaction.atomic
def update_event(*, actor, event: Event, changes: dict[str, Any], participants: list[int] | None = None,
                 externals: list[dict] | None = None) -> Event:
    """F05 / A08 — RG05–RG10. A new time sets accepted / tentative answers back to invited (RG09)."""
    ensure_enabled("calendar", event.entity_id)  # module 3
    ev = _locked(event)
    if ev.status == S.CANCELLED:
        raise InvalidTransition(ev.status, "update")                       # RG08
    if not can_edit(actor, ev):
        raise PermissionDenied(perms.CHANGE)
    unknown = set(changes) - EVENT_FIELDS
    if unknown:
        raise ValidationError({f: [_("This field cannot be changed.")] for f in sorted(unknown)})
    now = timezone.now()
    if ev.end <= now and set(changes) - AFTER_END_FIELDS:                  # RG10
        raise ValidationError({"__all__": [_("The event is over: only the description and category can change.")]})
    before = {f: getattr(ev, f) for f in changes}
    if "calendar_id" in changes and str(changes["calendar_id"]) != str(ev.calendar_id):
        cal = Calendar.objects.filter(pk=changes["calendar_id"], entity_id=ev.entity_id).first()
        if cal is None or not can_write(actor, cal):
            raise ValidationError({"calendar": [_("Choose a calendar you can write to.")]})
    for f, v in changes.items():
        setattr(ev, f, v.strip() if isinstance(v, str) and f in {"title", "location"} else v)
    _check_dates(ev)
    _check_category(ev)
    ev.full_clean(exclude=["calendar"])
    rescheduled = before.get("start", ev.start) != ev.start or before.get("end", ev.end) != ev.end

    removed: list[int] = []
    if participants is not None or externals is not None:
        current = {p.user_id: p for p in ev.participants.filter(user__isnull=False) if p.user_id}
        ids, ext = _participants(ev.entity_id, participants if participants is not None else list(current),
                                 externals if externals is not None else [
                                     {"name": p.external_name, "email": p.external_email}
                                     for p in ev.participants.filter(user__isnull=True)], ev.organizer_id)
        removed = [u for u in current if u not in ids]
        ev.participants.filter(user_id__in=removed).delete()
        Reminder.objects.filter(event=ev, user_id__in=removed).delete()
        for uid in ids:
            if uid not in current:
                EventParticipant.objects.create(event=ev, user_id=uid)
                _set_reminders(ev, get_user_model()(pk=uid), None)
        if externals is not None:
            ev.participants.filter(user__isnull=True).delete()
            EventParticipant.objects.bulk_create([EventParticipant(event=ev, external_name=n, external_email=e)
                                                  for n, e in ext])
    _check_conflicts(ev, {ev.organizer_id, *ev.participants.filter(user__isnull=False)
                          .exclude(response=R.DECLINED).values_list("user_id", flat=True)})
    if rescheduled:
        ev.participants.filter(response__in=[R.ACCEPTED, R.TENTATIVE]).update(response=R.INVITED, answered_at=None)
        Reminder.objects.filter(event=ev).update(acknowledged_at=None)
    ev.updated_by = actor
    ev.save()
    changed = {f: [str(before[f]), str(getattr(ev, f))] for f in changes if before[f] != getattr(ev, f)}
    if changed or removed:
        audit.log(actor=actor, action=events.EVENT_UPDATED, obj=ev, data={"fields": changed, "removed": removed})
        events.emit(events.EVENT_UPDATED, **events.payload(ev, actor, rescheduled=rescheduled,
                                                           old_start=str(before.get("start", "")),
                                                           changed=sorted(changed)))
    for uid in removed:
        events.emit(events.PARTICIPANT_REMOVED, event_id=str(ev.id), entity_id=ev.entity_id, user_id=uid,
                    actor_id=actor.pk)
    return ev


@transaction.atomic
def confirm_event(*, actor, event: Event) -> Event:
    """tentative → confirmed (05-etats), before the start."""
    ensure_enabled("calendar", event.entity_id)  # module 3
    ev = _locked(event)
    if ev.status != S.TENTATIVE:
        raise InvalidTransition(ev.status, "confirm")
    if not can_edit(actor, ev):
        raise PermissionDenied(perms.CHANGE)
    if ev.start <= timezone.now():
        raise ValidationError({"__all__": [_("The event has started.")]})
    ev.status, ev.updated_by = S.CONFIRMED, actor
    ev.save(update_fields=["status", "updated_by", "updated_at"])
    audit.log(actor=actor, action=events.EVENT_UPDATED, obj=ev, data={"status": [S.TENTATIVE, S.CONFIRMED]})
    events.emit(events.EVENT_UPDATED, **events.payload(ev, actor, changed=["status"]))
    return ev


# ── F06 cancel (A09) ───────────────────────────────────────────────────────────────────────
@transaction.atomic
def cancel_event(*, actor, event: Event, reason: str) -> Event:
    """F06 / A09 — RG08: reason required; the event is kept, never deleted."""
    ensure_enabled("calendar", event.entity_id)  # module 3
    ev = _locked(event)
    if ev.status == S.CANCELLED:
        raise InvalidTransition(ev.status, "cancel")
    if not can_cancel(actor, ev):
        raise PermissionDenied(perms.CANCEL)
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError({"reason": [_("Give the reason for the cancellation.")]})
    ev.status, ev.cancel_reason, ev.cancelled_at, ev.updated_by = S.CANCELLED, reason[:500], timezone.now(), actor
    ev.save(update_fields=["status", "cancel_reason", "cancelled_at", "updated_by", "updated_at"])
    audit.log(actor=actor, action=events.EVENT_CANCELLED, obj=ev, data={"reason": ev.cancel_reason})
    events.emit(events.EVENT_CANCELLED, **events.payload(ev, actor, reason=ev.cancel_reason))
    return ev


# ── F04 answer (A06) ───────────────────────────────────────────────────────────────────────
@transaction.atomic
def answer_invitation(*, actor, event: Event, response: str, comment: str = "") -> EventParticipant:
    """F04 / A06 — RG10: only the invited person, before the start, on a non-cancelled event."""
    ensure_enabled("calendar", event.entity_id)  # module 3
    ev = _locked(event)
    part = EventParticipant.objects.select_for_update().filter(event=ev, user_id=actor.pk).first()
    if part is None:
        raise PermissionDenied("calendar.answer_invitation")
    if ev.status == S.CANCELLED:
        raise InvalidTransition(ev.status, "answer")
    if response not in (R.ACCEPTED, R.DECLINED, R.TENTATIVE):
        raise ValidationError({"response": [_("Choose accept, decline or tentative.")]})
    if ev.start <= timezone.now():
        raise ValidationError({"__all__": [_("The event has started.")]})
    old = part.response
    part.response, part.comment, part.answered_at = response, (comment or "").strip()[:500], timezone.now()
    part.save(update_fields=["response", "comment", "answered_at"])
    audit.log(actor=actor, action=events.INVITATION_ANSWERED, obj=ev,
              data={"user": actor.get_username(), "response": [old, response], "comment": part.comment})
    events.emit(events.INVITATION_ANSWERED, event_id=str(ev.id), entity_id=ev.entity_id, user_id=actor.pk,
                response=response, organizer_id=ev.organizer_id)
    return part


# ── F08 reminders (A13) ────────────────────────────────────────────────────────────────────
@transaction.atomic
def set_my_reminders(*, actor, event: Event, minutes: list[int]) -> list[int]:
    """F08.2 — the organizer and the participants choose their own reminders."""
    ensure_enabled("calendar", event.entity_id)  # module 3
    if event.organizer_id != actor.pk and not event.participants.filter(user_id=actor.pk).exists():
        raise PermissionDenied("calendar.set_reminders")
    _set_reminders(event, actor, minutes)
    return sorted(Reminder.objects.filter(event=event, user=actor).values_list("minutes_before", flat=True))


def acknowledge_reminder(*, actor, reminder_id: int) -> Reminder:
    """F08.3 — personal acknowledgement."""
    rem = Reminder.objects.filter(pk=reminder_id, user=actor).first()
    if rem is None:
        raise PermissionDenied("calendar.acknowledge_reminder")
    if rem.acknowledged_at is None:
        rem.acknowledged_at = timezone.now()
        rem.save(update_fields=["acknowledged_at"])
    return rem


# ── RG15 (scheduled task) ──────────────────────────────────────────────────────────────────
def anonymise_external_participants(*, now: dt.datetime | None = None) -> int:
    """External names and emails are erased P13 days after the end of the event."""
    now = now or timezone.now()
    count = 0
    pending = (EventParticipant.objects.filter(user__isnull=True, anonymised_at__isnull=True)
               .select_related("event"))
    for p in pending:
        days = int(setting("privacy.external_retention_days", p.event.entity_id))
        if p.event.end + dt.timedelta(days=days) <= now:
            p.external_name, p.external_email, p.anonymised_at = _("External participant"), "", now
            p.save(update_fields=["external_name", "external_email", "anonymised_at"])
            count += 1
    return count
