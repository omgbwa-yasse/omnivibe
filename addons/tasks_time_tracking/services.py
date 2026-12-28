"""Time tracking on tasks.

RG01 — one running stopwatch per person: starting another stops the running one first.
RG02 — only the assignee of the task (or anyone when it is unassigned) times it; a done or cancelled task
       is no longer timed, and completing a task (tasks.completed) stops its stopwatches.
RG03 — a manual entry gives its start and end (same day, at most P01 hours, 12); minutes are computed, rounded
       up to P02 minutes (1 = no rounding).
RG04 — totals: `total(task)` and `GET tasks_time_tracking/summary?entity=&since=` per task and per person.
"""
from __future__ import annotations

import math

from django.db.models import Sum
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.http import JsonResponse
from django.utils import timezone
from django.utils.dateparse import parse_date

from omni.core.settings import get_setting
from omni.sector import RuleError

from .models import Entry


def _setting(entity_id, key, default):
    try:
        return int(get_setting("tasks_time_tracking", key, entity=entity_id) or default)
    except Exception:  # noqa: BLE001
        return default


def _minutes(e: Entry) -> int:
    raw = (e.ended_at - e.started_at).total_seconds() / 60
    step = max(1, _setting(e.entity_id, "rounding_minutes", 1))
    return int(math.ceil(raw / step) * step) if raw > 0 else 0


@receiver(pre_save, sender=Entry)
def _check(sender, instance: Entry, **_):
    e = instance
    e.entity_id = e.task.entity_id
    if not e.pk:
        if e.task.status in ("done", "cancelled"):
            raise RuleError("RG02", "This task is closed.", "task")
        if e.task.assignee_id and e.task.assignee_id != e.user_id:
            raise RuleError("RG02", "Only the assignee times this task.", "task")
    if e.ended_at:
        if timezone.localtime(e.ended_at).date() != timezone.localtime(e.started_at).date():
            raise RuleError("RG03", "An entry stays within one day.", "ended_at")
        if (e.ended_at - e.started_at).total_seconds() > _setting(e.entity_id, "max_hours", 12) * 3600:
            raise RuleError("RG03", "This entry is too long.", "ended_at")
        e.minutes = _minutes(e)


def start(task, user, note: str = "") -> Entry:
    running = Entry.objects.filter(user=user, ended_at__isnull=True).first()
    if running:
        stop(running)
    return Entry.objects.create(entity_id=task.entity_id, task=task, user=user, started_at=timezone.now(), note=note,
                                created_by=user)


def stop(e: Entry, *, actor=None, **_) -> Entry:
    if e.ended_at:
        raise RuleError("RG01", "This stopwatch is already stopped.")
    now = timezone.now()
    local = timezone.localtime(e.started_at)
    end_of_day = local.replace(hour=23, minute=59, second=59)
    e.ended_at = min(now, end_of_day)
    e.save()
    return e


def total(task) -> int:
    return Entry.objects.filter(task=task, ended_at__isnull=False).aggregate(m=Sum("minutes"))["m"] or 0


def on_task_closed(event: str, payload: dict) -> None:
    for e in Entry.objects.filter(task_id=payload.get("task_id"), ended_at__isnull=True):
        stop(e)


def start_view(request):
    import json

    from modules.tasks.models import Task
    if request.method != "POST":
        return JsonResponse({"detail": "POST"}, status=405)
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    body = json.loads(request.body or b"{}")
    from modules.tasks.selectors import visible_tasks
    task = visible_tasks(request.user).filter(pk=body.get("task")).first()
    if task is None:
        return JsonResponse({"detail": "not found"}, status=404)
    try:
        e = start(task, request.user, str(body.get("note", ""))[:300])
    except RuleError as err:
        return JsonResponse({"detail": str(err)}, status=422)
    return JsonResponse({"id": e.pk, "task": str(task.pk), "started_at": e.started_at.isoformat()}, status=201)


def summary_view(request):
    from omni.core.permissions import has_perm
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    try:
        entity_id = int(request.GET.get("entity") or 0)
    except ValueError:
        entity_id = 0
    if not entity_id or not has_perm(request.user, "tasks_time_tracking.view", entity_id=entity_id):
        return JsonResponse({"detail": "forbidden"}, status=403)
    qs = Entry.objects.filter(entity_id=entity_id, ended_at__isnull=False)
    if since := parse_date(request.GET.get("since", "") or ""):
        qs = qs.filter(started_at__date__gte=since)
    return JsonResponse({
        "by_task": [{"task": str(r["task"]), "title": r["task__title"], "minutes": r["m"]} for r in
                    qs.values("task", "task__title").annotate(m=Sum("minutes")).order_by("-m")[:200]],
        "by_person": [{"user": r["user"], "name": f"{r['user__first_name']} {r['user__last_name']}".strip()
                       or r["user__username"], "minutes": r["m"]} for r in
                      qs.values("user", "user__first_name", "user__last_name", "user__username")
                      .annotate(m=Sum("minutes")).order_by("-m")]})
