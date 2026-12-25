"""Add-on projects_gantt — RG01 a task has a start and an end (end ≥ start) inside nothing else: the project dates
are only shown; RG02 a dependency links two tasks of the same project, never in a loop; RG03 finish-to-start: the
successor starts after the predecessor's end + lag (P02 working days), and with P01 a slip pushes the successors
(keeping their duration); RG04 critical path = tasks without slack on the longest chain to the project end."""
from __future__ import annotations

import datetime as dt
from collections import defaultdict

from django.core.exceptions import ValidationError
from django.db import transaction

from modules.projects import permissions as P
from modules.projects.models import Project, ProjectTask
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from .models import Dependency, Schedule

NAME = "projects_gantt"


def _can_change(actor, project: Project) -> None:
    ensure_perm(actor, P.CHANGE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)


def add_days(d: dt.date, n: int, working: bool) -> dt.date:
    if not working:
        return d + dt.timedelta(days=n)
    step = 1 if n >= 0 else -1
    while n:
        d += dt.timedelta(days=step)
        if d.weekday() < 5:
            n -= step
    return d


def default_schedule(link: ProjectTask) -> Schedule:
    """A task not yet planned: from the project start to its due date (or one day)."""
    p = link.project
    end = link.task.due_on or p.start_date
    start = min(p.start_date, end)
    return Schedule(link=link, start_on=start, end_on=end)


def _schedules(project: Project) -> dict[int, Schedule]:
    links = ProjectTask.objects.filter(project=project).select_related("task", "project")
    have = {s.link_id: s for s in Schedule.objects.filter(link__project=project)}
    return {lk.pk: have.get(lk.pk) or default_schedule(lk) for lk in links}


def _edges(project: Project) -> list[Dependency]:
    return list(Dependency.objects.filter(predecessor__project=project))


def _creates_loop(edges: list[tuple[int, int]], new: tuple[int, int]) -> bool:
    nxt = defaultdict(list)
    for a, b in edges + [new]:
        nxt[a].append(b)
    seen, stack = set(), [new[1]]
    while stack:
        n = stack.pop()
        if n == new[0]:
            return True
        if n not in seen:
            seen.add(n)
            stack.extend(nxt[n])
    return False


def propagate(project: Project, scheds: dict[int, Schedule]) -> list[int]:
    """RG03 — push successors forward (never pull them back); returns the moved link ids."""
    working = bool(get_setting(NAME, "working_days", entity=project.entity_id))
    edges = _edges(project)
    moved, changed = [], True
    for _ in range(len(scheds) + 1):          # at most one pass per task on a DAG
        if not changed:
            break
        changed = False
        for e in edges:
            pre, suc = scheds[e.predecessor_id], scheds[e.successor_id]
            earliest = add_days(pre.end_on, 1 + e.lag_days, working)
            if suc.start_on < earliest:
                length = (suc.end_on - suc.start_on).days
                suc.start_on, suc.end_on = earliest, earliest + dt.timedelta(days=length)
                moved.append(e.successor_id)
                changed = True
    return moved


def _save(scheds: dict[int, Schedule], ids) -> None:
    for i in set(ids):
        s = scheds[i]
        Schedule.objects.update_or_create(link_id=i, defaults={"start_on": s.start_on, "end_on": s.end_on,
                                                               "progress": s.progress})


@transaction.atomic
def set_schedule(*, actor, link: ProjectTask, start_on: dt.date, end_on: dt.date, progress: int | None = None) -> dict:
    """RG01 / RG03."""
    project = link.project
    _can_change(actor, project)
    if end_on < start_on:
        raise ValidationError({"end_on": ["La fin doit suivre le début."]})
    scheds = _schedules(project)
    s = scheds[link.pk]
    s.start_on, s.end_on = start_on, end_on
    if progress is not None:
        if not 0 <= int(progress) <= 100:
            raise ValidationError({"progress": ["Avancement entre 0 et 100 %."]})
        s.progress = int(progress)
    moved = propagate(project, scheds) if get_setting(NAME, "auto_shift", entity=project.entity_id) else []
    _save(scheds, [link.pk, *moved])
    return chart(project)


@transaction.atomic
def add_dependency(*, actor, predecessor: ProjectTask, successor: ProjectTask, lag_days: int = 0) -> Dependency:
    """RG02 / RG03."""
    project = predecessor.project
    _can_change(actor, project)
    if successor.project_id != project.pk:
        raise ValidationError({"successor": ["Les deux tâches doivent appartenir au même projet."]})
    if predecessor.pk == successor.pk:
        raise ValidationError({"successor": ["Une tâche ne dépend pas d'elle-même."]})
    edges = [(e.predecessor_id, e.successor_id) for e in _edges(project)]
    if (predecessor.pk, successor.pk) in edges:
        raise ValidationError({"successor": ["Cette dépendance existe déjà."]})
    if _creates_loop(edges, (predecessor.pk, successor.pk)):
        raise ValidationError({"successor": ["Cette dépendance créerait une boucle."]})
    dep = Dependency.objects.create(predecessor=predecessor, successor=successor, lag_days=int(lag_days))
    scheds = _schedules(project)
    _save(scheds, propagate(project, scheds))
    return dep


def remove_dependency(*, actor, dep: Dependency) -> None:
    _can_change(actor, dep.predecessor.project)
    dep.delete()


def critical(project: Project, scheds: dict[int, Schedule]) -> set[int]:
    """RG04 — backward pass from the latest end: zero slack tasks."""
    edges = _edges(project)
    if not scheds:
        return set()
    end = max(s.end_on for s in scheds.values())
    late_finish = {i: end for i in scheds}
    succ = defaultdict(list)
    for e in edges:
        succ[e.predecessor_id].append(e)
    order = sorted(scheds, key=lambda i: scheds[i].end_on, reverse=True)
    for _ in range(len(scheds)):
        for i in order:
            for e in succ[i]:
                s = scheds[e.successor_id]
                late_start = late_finish[e.successor_id] - (s.end_on - s.start_on)
                late_finish[i] = min(late_finish[i], late_start - dt.timedelta(days=1 + e.lag_days))
    return {i for i, s in scheds.items() if late_finish[i] <= s.end_on}


def chart(project: Project) -> dict:
    scheds = _schedules(project)
    crit = critical(project, scheds)
    links = ProjectTask.objects.filter(project=project).select_related("task", "milestone")
    tasks = []
    for lk in links:
        s = scheds[lk.pk]
        tasks.append({"id": lk.pk, "task_id": str(lk.task_id), "title": lk.task.title, "status": lk.task.status,
                      "assignee": str(lk.task.assignee or ""), "milestone": lk.milestone.name if lk.milestone else "",
                      "start_on": s.start_on.isoformat(), "end_on": s.end_on.isoformat(), "progress": s.progress,
                      "planned": s.pk is not None, "critical": lk.pk in crit,
                      "due_on": lk.task.due_on.isoformat() if lk.task.due_on else None})
    tasks.sort(key=lambda t: (t["start_on"], t["end_on"], t["title"]))
    deps = [{"id": e.pk, "predecessor": e.predecessor_id, "successor": e.successor_id, "lag_days": e.lag_days}
            for e in _edges(project)]
    ends = [t["end_on"] for t in tasks]
    return {"project": {"id": str(project.pk), "name": project.name, "code": project.code,
                        "start_date": project.start_date.isoformat(), "end_date": project.end_date.isoformat(),
                        "planned_end": max(ends) if ends else None,
                        "late": bool(ends) and max(ends) > project.end_date.isoformat()},
            "tasks": tasks, "dependencies": deps,
            "milestones": [{"name": m.name, "due_date": m.due_date.isoformat(), "status": m.status}
                           for m in project.milestones.all()]}
