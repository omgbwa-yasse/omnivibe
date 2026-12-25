"""F09 — conformity checks of a shift against its neighbours (RG01, RG05–RG09, RG11).

`check()` returns (blocking, warnings): lists of {code, message}. RG01 is always blocking; RG05–RG08 follow P10;
RG09 (approved absence) is blocking; RG11 (qualification) is blocking when module 129 marks the
qualification type as blocking, else a warning.
"""
from __future__ import annotations

import datetime as dt
from importlib import import_module

from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import is_enabled

from ..models import Shift
from ..settings import as_bool, as_int, setting

ACTIVE = Shift.Status.PLANNED


def _issue(code: str, message: str) -> dict:
    return {"code": code, "message": message}


def week_bounds(day: dt.date) -> tuple[dt.date, dt.date]:
    monday = day - dt.timedelta(days=day.weekday())
    return monday, monday + dt.timedelta(days=6)


def night_minutes(starts_at: dt.datetime, ends_at: dt.datetime, entity_id: int) -> int:
    """Minutes of [starts_at, ends_at[ inside the night range P09 (which may cross midnight)."""
    try:
        a, b = (dt.time.fromisoformat(x.strip()) for x in str(setting("night.range", entity_id)).split("-"))
    except ValueError:
        return 0
    start, end = timezone.localtime(starts_at), timezone.localtime(ends_at)
    total, day = 0, start.date() - dt.timedelta(days=1)
    while day <= end.date():
        n0 = timezone.make_aware(dt.datetime.combine(day, a))
        n1 = timezone.make_aware(dt.datetime.combine(day if b > a else day + dt.timedelta(days=1), b))
        lo, hi = max(start, n0), min(end, n1)
        if hi > lo:
            total += int((hi - lo).total_seconds() // 60)
        day += dt.timedelta(days=1)
    return total


def _work(shifts) -> list[Shift]:
    return [s for s in shifts if s.kind == "work"]


def check(shift: Shift, *, exclude_ids: tuple = ()) -> tuple[list[dict], list[dict]]:
    entity_id = shift.entity_id
    blocking, warnings = [], []
    legal_mode = blocking if as_bool("rules.blocking", entity_id) else warnings
    monday, sunday = week_bounds(shift.date)
    others = list(Shift.objects.filter(employee_id=shift.employee_id, status=ACTIVE,
                                       date__gte=monday - dt.timedelta(days=1),
                                       date__lte=sunday + dt.timedelta(days=1))
                  .exclude(pk__in=[shift.pk, *exclude_ids]))
    # RG01 — overlap.
    for o in others:
        if o.starts_at < shift.ends_at and shift.starts_at < o.ends_at:
            blocking.append(_issue("RG01", _("Overlaps another shift on %(d)s.") % {"d": o.date}))
            break
    if shift.kind == "work":
        work = sorted(_work([*others, shift]), key=lambda s: s.starts_at)
        # RG05 — daily rest between consecutive shifts.
        rest_min = as_int("rest.daily_hours", entity_id) * 60
        for prev, nxt in zip(work, work[1:], strict=False):
            # Split shifts of one same day are allowed: the daily rest is measured between working days.
            if shift in (prev, nxt) and prev.date != nxt.date and nxt.starts_at >= prev.ends_at:
                gap = (nxt.starts_at - prev.ends_at).total_seconds() / 60
                if gap < rest_min:
                    legal_mode.append(_issue("RG05", _("Less than %(h)s h of rest between two shifts.")
                                             % {"h": rest_min // 60}))
                    break
        # RG07 — daily maximum.
        day_minutes = sum(s.minutes for s in work if s.date == shift.date)
        if day_minutes > as_int("max.daily_hours", entity_id) * 60:
            legal_mode.append(_issue("RG07", _("More than %(h)s h of work on %(d)s.")
                                     % {"h": as_int("max.daily_hours", entity_id), "d": shift.date}))
        week = [s for s in work if monday <= s.date <= sunday]
        # RG08 — weekly maximum.
        if sum(s.minutes for s in week) > as_int("max.weekly_hours", entity_id) * 60:
            legal_mode.append(_issue("RG08", _("More than %(h)s h of work in the week.")
                                     % {"h": as_int("max.weekly_hours", entity_id)}))
        # RG06 — weekly rest: longest free stretch of the week.
        need = as_int("rest.weekly_hours", entity_id) * 60
        if need:
            w0 = timezone.make_aware(dt.datetime.combine(monday, dt.time.min))
            w1 = w0 + dt.timedelta(days=7)
            cursor, longest = w0, 0.0
            for s in sorted(week, key=lambda x: x.starts_at):
                longest = max(longest, (max(s.starts_at, w0) - cursor).total_seconds() / 60)
                cursor = max(cursor, min(s.ends_at, w1))
            longest = max(longest, (w1 - cursor).total_seconds() / 60)
            if longest < need:
                legal_mode.append(_issue("RG06", _("No weekly rest of %(h)s consecutive hours.")
                                         % {"h": need // 60}))
    # RG09 — known approved absence (module 33 when enabled).
    if is_enabled("attendance", entity_id):
        from modules.attendance.interface import approved_absences
        for s, e in approved_absences([shift.employee_id], shift.date, shift.date).get(str(shift.employee_id), []):
            if s <= shift.date <= e:
                blocking.append(_issue("RG09", _("The employee is on approved leave that day.")))
                break
    # RG11 — qualification (module 129 when it offers an interface).
    if shift.post_id and shift.post.qualification:
        try:
            training = import_module("modules.training.interface")
        except ModuleNotFoundError:
            training = None
        if training and is_enabled("training", entity_id) and \
                not training.has_qualification(shift.employee_id, shift.post.qualification, shift.date):
            qtype = training.qualification_type(shift.post.qualification, entity_id) or {}
            issue = _issue("RG11", _("Required qualification missing: %(q)s.") % {"q": shift.post.qualification})
            (blocking if qtype.get("blocking") else warnings).append(issue)   # 129 decision D2
    return blocking, warnings
