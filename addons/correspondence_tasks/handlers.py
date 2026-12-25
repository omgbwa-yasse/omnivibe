"""Add-on "Processing tasks" (116 → 12): one task per mail to process.

It never touches the Correspondence code: it reacts to its events and drives tasks through the
Tasks services, on behalf of the system (the mail action itself was already authorized).

- mail.assigned  → create the task for the unit, or move the open one to the new unit
- mail.answered, mail.closed, mail.dismissed → complete the open task
"""
from __future__ import annotations

import logging

from django.utils.translation import gettext as _

from modules.tasks.models import Task
from modules.tasks.services import task as tasks
from omni.events import bus

logger = logging.getLogger("omni.correspondence_tasks")
SOURCE = "correspondence.mail"


def _open_task(payload: dict) -> Task | None:
    return Task.objects.filter(entity_id=payload["entity_id"], source_type=SOURCE, source_id=payload["mail_id"],
                               status__in=Task.OPEN).first()


def on_mail_assigned(event: str, payload: dict) -> None:
    task = _open_task(payload)
    if task is None:
        tasks.create_task(
            actor=None, system=True, entity_id=payload["entity_id"], unit_id=payload["assigned_unit_id"],
            title=_("Process mail %(number)s") % {"number": payload["number"]},
            source=(SOURCE, payload["mail_id"], payload["number"]))
    elif task.unit_id != payload["assigned_unit_id"]:
        tasks.assign_task(task=task, actor=None, system=True, assignee_id=None, unit_id=payload["assigned_unit_id"])


def on_mail_finished(event: str, payload: dict) -> None:
    task = _open_task(payload)
    if task is None:
        return
    if task.subtasks.filter(status__in=Task.OPEN).exists():
        logger.info("task %s left open: it still has open subtasks", task.pk)
        return
    tasks.complete_task(task=task, actor=None, system=True)


def _safe(handler):
    """An add-on failure must never break the parent module: the mail is already committed."""
    def wrapper(event: str, payload: dict) -> None:
        try:
            handler(event, payload)
        except Exception:  # noqa: BLE001 — logged with traceback, then swallowed on purpose
            logger.exception("add-on handler failed for %s %s", event, payload.get("number"))
    wrapper.__wrapped__ = handler  # type: ignore[attr-defined]
    return wrapper


def register() -> None:
    bus.subscribe("mail.assigned", _safe(on_mail_assigned))
    for event in ("mail.answered", "mail.closed", "mail.dismissed"):
        bus.subscribe(event, _safe(on_mail_finished))
