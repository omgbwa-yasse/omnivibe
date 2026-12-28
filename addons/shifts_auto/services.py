"""Automatic planner: fills a draft roster from the needs (Requirement: post × shift type × weekday × headcount).

RG01 — only a draft roster is filled; shifts already planned count towards the need (never duplicated).
RG02 — candidates are the employees of the roster's unit (or of its teams) with a contract in force that day,
       not already working that day; every candidate shift goes through the planning rules of module 78
       (rest, weekly maximum, overlaps, leave): a blocking rule skips the candidate.
RG03 — the hours are balanced: the candidate with the fewest planned hours in the roster is chosen first.
RG04 — places that no one can take are listed (date, post, shift type, missing headcount), never forced.
"""
from __future__ import annotations

import datetime as dt
from collections import defaultdict

from django.core.exceptions import ValidationError

from omni.sector import RuleError, transition

from .models import Run


def candidates(roster):
    from modules.hr.models import Employee
    from modules.shifts.models import Team
    team_ids = Team.objects.filter(unit_id=roster.unit_id).values_list("members__employee_id", flat=True)
    qs = Employee.objects.filter(entity_id=roster.entity_id).exclude(status__in=("draft", "left"))
    ids = set(qs.filter(unit_id=roster.unit_id).values_list("pk", flat=True)) | {i for i in team_ids if i}
    return list(qs.filter(pk__in=ids).order_by("last_name", "first_names"))


def _hours(shift) -> float:
    return max(0.0, (shift.ends_at - shift.starts_at).total_seconds() / 3600 - (shift.break_minutes or 0) / 60)


def fill(run: Run, *, actor=None, **_):
    from modules.shifts.models import Requirement, Roster, Shift
    from modules.shifts.services.roster import add_shift, build_shift
    from modules.shifts.services.rules import check
    roster = run.roster
    if roster.status != Roster.Status.DRAFT:
        raise RuleError("RG01", "Only a draft roster is filled automatically.")
    needs = list(Requirement.objects.filter(entity_id=roster.entity_id, post__unit_id=roster.unit_id)
                 .select_related("post", "shift_type"))
    if not needs:
        raise RuleError("RG01", "No need is defined for the posts of this unit.")
    people = candidates(roster)
    active = list(Shift.objects.filter(roster=roster, status=Shift.Status.PLANNED))
    hours = defaultdict(float)
    busy = set()
    for s in active:
        hours[s.employee_id] += _hours(s)
        busy.add((s.employee_id, s.date))
    created, gaps = 0, []
    day = roster.starts_on
    while day <= roster.ends_on:
        for need in (n for n in needs if n.weekday == day.weekday()):
            have = sum(1 for s in active if s.date == day and s.post_id == need.post_id
                       and s.shift_type_id == need.shift_type_id)
            missing = need.headcount - have
            for person in sorted(people, key=lambda e: (hours[e.pk], e.last_name)):
                if missing <= 0:
                    break
                if (person.pk, day) in busy:
                    continue
                try:
                    probe = build_shift(roster=roster, employee=person, date=day, shift_type=need.shift_type,
                                        post=need.post)
                except ValidationError:
                    continue
                blocking, _w = check(probe)
                if blocking:
                    continue
                shift, _w = add_shift(actor=actor, roster=roster, employee=person, date=day,
                                      shift_type=need.shift_type, post=need.post, note="Planification automatique")
                active.append(shift)
                busy.add((person.pk, day))
                hours[person.pk] += _hours(shift)
                created += 1
                missing -= 1
            if missing > 0:
                gaps.append({"date": day.isoformat(), "post": need.post.name, "shift_type": need.shift_type.name,
                             "missing": missing})
        day += dt.timedelta(days=1)
    run.filled, run.unfilled, run.details = created, sum(g["missing"] for g in gaps), gaps
    transition(run, Run.State.DONE, allowed=(Run.State.READY, Run.State.DONE), action="fill")
    run.save()
    return run
