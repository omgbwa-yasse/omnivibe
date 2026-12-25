"""Add-on tasks_recurring: RG01 next date, RG02 one task per due date, RG03 skip while the previous is open."""

from __future__ import annotations

import calendar
import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from modules.tasks.models import Task
from modules.tasks.services.task import create_task
from omni.core import audit
from omni.core.settings import get_setting

from .models import Rule

NAME = "tasks_recurring"


def advance(rule: Rule, day: dt.date) -> dt.date:
    """RG01 — next occurrence after `day`."""
    n = max(rule.interval, 1)
    if rule.frequency == Rule.Frequency.DAILY:
        return day + dt.timedelta(days=n)
    if rule.frequency == Rule.Frequency.WEEKLY:
        return day + dt.timedelta(weeks=n)
    m = day.month - 1 + n
    y, m = day.year + m // 12, m % 12 + 1
    return dt.date(y, m, min(day.day, calendar.monthrange(y, m)[1]))


def save_rule(*, entity_id: int, actor, data: dict) -> Rule:
    title = (data.get("title") or "").strip()
    errors = {}
    if not title:
        errors["title"] = ["Titre obligatoire."]
    if data.get("frequency", "weekly") not in Rule.Frequency.values:
        errors["frequency"] = ["Fréquence inconnue."]
    try:
        start = dt.date.fromisoformat(str(data.get("next_on") or timezone.localdate()))
        interval = int(data.get("interval") or 1)
        if not 1 <= interval <= 365:
            raise ValueError
    except ValueError:
        errors["next_on"] = ["Date ou intervalle invalide."]
    if errors:
        raise ValidationError(errors)
    rule = Rule.objects.create(
        entity_id=entity_id,
        title=title[:200],
        description=data.get("description", ""),
        priority=data.get("priority") or "normal",
        assignee_id=data.get("assignee") or None,
        frequency=data.get("frequency", "weekly"),
        interval=interval,
        next_on=start,
        created_by=actor,
    )
    audit.log(actor=actor, action="tasks_recurring.created", obj=rule, entity_id=entity_id, data={"title": title})
    return rule


def run(entity_id: int, *, on: dt.date | None = None, actor=None) -> int:
    """RG02/RG03 — create the tasks whose date (minus P01 days) is reached."""
    on = on or timezone.localdate()
    lead = int(get_setting(NAME, "lead_days", entity=entity_id) or 0)
    skip = get_setting(NAME, "skip_if_open", entity=entity_id) not in (False, "false", "0")
    made = 0
    for rule in Rule.objects.filter(entity_id=entity_id, active=True, next_on__lte=on + dt.timedelta(days=lead)):
        with transaction.atomic():
            rule = Rule.objects.select_for_update().get(pk=rule.pk)
            while rule.active and rule.next_on <= on + dt.timedelta(days=lead):
                if rule.ends_on and rule.next_on > rule.ends_on:
                    rule.active = False
                    break
                previous = Task.objects.filter(pk=rule.last_task_id).first() if rule.last_task_id else None
                if not (skip and previous and previous.is_open):
                    task = create_task(
                        actor=actor,
                        entity_id=entity_id,
                        title=rule.title,
                        description=rule.description,
                        priority=rule.priority,
                        due_on=rule.next_on,
                        assignee_id=rule.assignee_id,
                        source=(NAME, str(rule.pk), rule.title),
                        system=True,
                    )
                    rule.last_task_id, rule.created = str(task.pk), rule.created + 1
                    made += 1
                rule.next_on = advance(rule, rule.next_on)
            rule.save()
    return made


def toggle(rule: Rule, actor) -> Rule:
    rule.active = not rule.active
    rule.save(update_fields=["active"])
    audit.log(
        actor=actor, action="tasks_recurring.toggled", obj=rule, entity_id=rule.entity_id, data={"active": rule.active}
    )
    return rule


def rows(entity_id: int) -> list[dict]:
    return [
        {
            "id": r.pk,
            "title": r.title,
            "frequency": r.frequency,
            "frequency_label": r.get_frequency_display(),
            "interval": r.interval,
            "next_on": r.next_on.isoformat(),
            "active": r.active,
            "created": r.created,
            "assignee": r.assignee.get_full_name() or r.assignee.get_username() if r.assignee_id else "",
            "priority": r.priority,
        }
        for r in Rule.objects.filter(entity_id=entity_id).select_related("assignee")
    ]
