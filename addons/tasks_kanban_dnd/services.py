"""Kanban board of the tasks.

RG01 — columns are the task statuses (to do, in progress, done; cancelled hidden): the board shows the tasks the
       user may see (module tasks' own visibility), filtered by assignee, unit or "mine".
RG02 — dropping a card in another column calls the native service: to do → in progress `start_task`;
       → done `complete_task`; done → to do `reopen_task`; done → in progress reopen then start.
       in progress → to do is not a native transition: refused. The rights are the tasks module's.
RG03 — the order inside a column is kept per task (rank between its new neighbours); it is shared by all.
"""
from __future__ import annotations

import json

from django.http import JsonResponse

from omni.sector import RuleError

from .models import Card

COLUMNS = ["todo", "in_progress", "done"]


def _rank(task) -> float:
    c = Card.objects.filter(task=task).first()
    return c.rank if c else float(task.created_at.timestamp())


def move(task, to: str, actor, *, before=None, after=None):
    from modules.tasks.services import task as svc
    if to not in COLUMNS:
        raise RuleError("RG02", "Unknown column.")
    frm = task.status
    if frm == "cancelled":
        raise RuleError("RG02", "A cancelled task is reopened from its record.")
    if frm != to:
        if frm == "in_progress" and to == "todo":
            raise RuleError("RG02", "A started task does not go back to « to do ».")
        if frm == "done":
            task = svc.reopen_task(task=task, actor=actor)
        if to == "in_progress" and task.status == "todo":
            task = svc.start_task(task=task, actor=actor)
        elif to == "done":
            task = svc.complete_task(task=task, actor=actor)
    lo = _rank(before) if before is not None else None
    hi = _rank(after) if after is not None else None
    if lo is not None and hi is not None:
        rank = (lo + hi) / 2
    elif lo is not None:
        rank = lo + 1
    elif hi is not None:
        rank = hi - 1
    else:
        rank = _rank(task)
    Card.objects.update_or_create(task=task, defaults={"entity_id": task.entity_id, "rank": rank})
    return task


def board(user, entity_id: int, *, mine: bool = False, unit=None, assignee=None) -> dict:
    from modules.tasks.selectors import visible_tasks
    qs = visible_tasks(user).filter(entity_id=entity_id, status__in=COLUMNS, parent__isnull=True)
    if mine:
        qs = qs.filter(assignee=user)
    if unit:
        qs = qs.filter(unit_id=unit)
    if assignee:
        qs = qs.filter(assignee_id=assignee)
    tasks = list(qs.select_related("assignee")[:600])
    ranks = dict(Card.objects.filter(task__in=tasks).values_list("task_id", "rank"))
    cols = {c: [] for c in COLUMNS}
    for t in sorted(tasks, key=lambda t: ranks.get(t.pk, t.created_at.timestamp())):
        cols[t.status].append({"id": str(t.pk), "title": t.title, "priority": t.priority,
                               "due_on": t.due_on.isoformat() if t.due_on else None, "overdue": t.overdue,
                               "assignee": (t.assignee.get_full_name() or t.assignee.username) if t.assignee else ""})
    return {"columns": [{"key": c, "cards": cols[c]} for c in COLUMNS]}


def board_view(request):
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    try:
        entity_id = int(request.GET.get("entity") or 0)
    except ValueError:
        entity_id = 0
    if not entity_id:
        return JsonResponse({"detail": "entity expected"}, status=400)
    return JsonResponse(board(request.user, entity_id, mine=request.GET.get("mine") == "1",
                              unit=request.GET.get("unit") or None, assignee=request.GET.get("assignee") or None))


def move_view(request):
    from django.core.exceptions import PermissionDenied, ValidationError

    from modules.tasks.selectors import visible_tasks
    if request.method != "POST":
        return JsonResponse({"detail": "POST"}, status=405)
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    body = json.loads(request.body or b"{}")
    qs = visible_tasks(request.user)
    task = qs.filter(pk=body.get("task")).first()
    if task is None:
        return JsonResponse({"detail": "not found"}, status=404)
    before = qs.filter(pk=body["before"]).first() if body.get("before") else None
    after = qs.filter(pk=body["after"]).first() if body.get("after") else None
    try:
        task = move(task, str(body.get("to", "")), request.user, before=before, after=after)
    except RuleError as e:
        return JsonResponse({"detail": str(e)}, status=422)
    except PermissionDenied:
        return JsonResponse({"detail": "Vous ne pouvez pas déplacer cette tâche."}, status=403)
    except (ValidationError, Exception) as e:  # noqa: BLE001 — native refusal (state, parent…)
        return JsonResponse({"detail": str(e)}, status=422)
    return JsonResponse({"id": str(task.pk), "status": task.status})
