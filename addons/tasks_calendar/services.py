"""Add-on tasks_calendar: RG01 open task with due date and assignee → one all-day event in the assignee's personal
calendar (private, so its title is not shown to others); RG02 date or assignee change moves it; RG03 done or
cancelled task → event removed; RG04 idempotent."""

from __future__ import annotations

from django.core.exceptions import ValidationError

import datetime as dt

from django.db import transaction
from django.utils import timezone

from modules.calendar.models import Event
from modules.calendar.services.calendar import ensure_personal_calendar
from modules.tasks.models import Task
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import Mirror

NAME = "tasks_calendar"


def _bounds(day: dt.date):
    tz = timezone.get_current_timezone()
    start = dt.datetime.combine(day, dt.time.min, tzinfo=tz)
    return start, start + dt.timedelta(days=1)


@transaction.atomic
def mirror(task: Task) -> Event | None:
    m = Mirror.objects.filter(task_id=str(task.pk)).select_related("event__calendar").first()
    wanted = task.is_open and task.due_on and task.assignee_id
    if not wanted or not is_enabled("calendar", task.entity_id):
        if m:
            ev = m.event
            m.delete()
            ev.delete()
        return None
    cal = ensure_personal_calendar(user=task.assignee, entity_id=task.entity_id)
    start, end = _bounds(task.due_on)
    title = f"{get_setting(NAME, 'prefix', entity=task.entity_id) or ''}{task.title}"[:200]
    if m:
        ev = m.event
        ev.calendar, ev.title, ev.start, ev.end, ev.organizer_id = cal, title, start, end, task.assignee_id
        ev.save(update_fields=["calendar", "title", "start", "end", "organizer", "updated_at"])
        return ev
    ev = Event.objects.create(
        entity_id=task.entity_id,
        calendar=cal,
        title=title,
        start=start,
        end=end,
        all_day=True,
        description=f"Tâche à rendre. Voir /tasks/{task.pk}",
        visibility="private",
        organizer_id=task.assignee_id,
        created_by_id=task.assignee_id,
        updated_by_id=task.assignee_id,
    )
    Mirror.objects.create(task_id=str(task.pk), event=ev)
    return ev


def on_task(event: str, payload: dict) -> None:
    eid = payload.get("entity_id")
    if not eid or not is_enabled(NAME, eid):
        return
    try:
        task = Task.objects.filter(pk=payload.get("task_id")).select_related("assignee").first()
    except ValidationError:  # not a task id (malformed payload): nothing to mirror
        return
    if task is not None:
        mirror(task)


def sync(entity_id: int) -> int:
    n = 0
    for t in Task.objects.filter(entity_id=entity_id, due_on__isnull=False, assignee__isnull=False).select_related(
        "assignee"
    ):
        n += mirror(t) is not None
    return n
