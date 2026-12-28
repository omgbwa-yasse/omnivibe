"""Recurring events (RFC 5545 RRULE, read by python-dateutil).

RG01 — the rule is a full RRULE (FREQ, INTERVAL, BYDAY, BYMONTHDAY, BYSETPOS, COUNT, UNTIL…); without COUNT or
       UNTIL the series is open-ended but never creates more than P02 occurrences (500) in total.
RG02 — occurrences are real events of module calendar, created by its own service (`create_event`) in the name
       of the organiser, with the same calendar, title, duration, place, category, visibility and participants,
       up to P01 days ahead (90); a daily task extends the horizon.
RG03 — an excluded date (EXDATE) is not created; one already created is cancelled through `cancel_event`.
       An occurrence refused by the calendar (conflict, rights) is kept with the reason, the others go on.
RG04 — `end_series` cancels the future occurrences and stops the series; past ones stay.
"""
from __future__ import annotations

import datetime as dt

from dateutil.rrule import rrulestr
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import RuleError, emit, transition

from .models import Occurrence, Series


def _setting(entity_id, key, default):
    try:
        return int(get_setting("calendar_recurrence", key, entity=entity_id) or default)
    except Exception:  # noqa: BLE001
        return default


def _rule(s: Series):
    try:
        return rrulestr(s.rrule.removeprefix("RRULE:"), dtstart=s.event.start)
    except (ValueError, TypeError) as e:
        raise RuleError("RG01", f"Invalid rule: {e}", "rrule") from e


@receiver(pre_save, sender=Series)
def _check(sender, instance: Series, **_):
    instance.rrule = instance.rrule.strip().upper()
    instance.entity_id = instance.event.entity_id
    _rule(instance)
    try:
        [dt.date.fromisoformat(d) for d in instance.exdates]
    except (ValueError, TypeError) as e:
        raise RuleError("RG03", "Excluded dates are YYYY-MM-DD.", "exdates") from e


def _copy(s: Series, start: dt.datetime):
    from modules.calendar.services.calendar import create_event
    ev = s.event
    users = [p.user_id for p in ev.participants.all() if p.user_id and p.user_id != ev.organizer_id]
    externals = [{"name": p.external_name, "email": p.external_email} for p in ev.participants.all()
                 if not p.user_id]
    return create_event(actor=ev.organizer, entity_id=ev.entity_id, title=ev.title, start=start,
                        end=start + (ev.end - ev.start), calendar_id=ev.calendar_id, all_day=ev.all_day,
                        location=ev.location, description=ev.description, category_id=ev.category_id,
                        visibility=ev.visibility, participants=users, externals=externals)


def generate(s: Series, *, actor=None, now=None, **_) -> Series:
    if s.state != Series.State.ACTIVE:
        raise RuleError("RG04", "This series has ended.")
    now = now or timezone.now()
    horizon = now + dt.timedelta(days=_setting(s.entity_id, "horizon_days", 90))
    cap = _setting(s.entity_id, "max_occurrences", 500)
    ex = set(s.exdates)
    known = set(Occurrence.objects.filter(series=s).values_list("start", flat=True))
    n = len(known)
    for start in _rule(s).between(s.event.start, horizon, inc=False):
        if n >= cap:
            break
        if start in known or start.date().isoformat() in ex:
            continue
        occ = Occurrence(entity_id=s.entity_id, series=s, start=start)
        try:
            occ.event = _copy(s, start)
        except Exception as e:  # noqa: BLE001 — RG03: kept with the reason
            occ.skipped = str(getattr(e, "message_dict", e))[:300]
        occ.save()
        n += 1
    s.generated_until = horizon
    s.save(update_fields=["generated_until"])
    _apply_exdates(s)
    emit("calendar_recurrence.generated", s, count=n)
    return s


def _apply_exdates(s: Series) -> None:
    from modules.calendar.services.calendar import cancel_event
    ex = set(s.exdates)
    for occ in Occurrence.objects.filter(series=s, event__isnull=False).exclude(event__status="cancelled"):
        if occ.start.date().isoformat() in ex:
            cancel_event(actor=s.event.organizer, event=occ.event, reason="Date exclue de la série")


def end_series(s: Series, *, actor=None, now=None, **_) -> Series:
    from modules.calendar.services.calendar import cancel_event
    now = now or timezone.now()
    transition(s, Series.State.ENDED, allowed=(Series.State.ACTIVE,), action="end_series")
    s.save()
    for occ in Occurrence.objects.filter(series=s, start__gt=now, event__isnull=False).exclude(
            event__status="cancelled"):
        cancel_event(actor=actor or s.event.organizer, event=occ.event, reason="Fin de la série")
    return s


def extend_all(now=None) -> int:
    n = 0
    for s in Series.objects.filter(state=Series.State.ACTIVE):
        generate(s, now=now)
        n += 1
    return n
