"""F08 — corrective and preventive actions, carried out as tasks of module 12 (RG12, RG13)."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.tasks.models import Task
from modules.tasks.services import task as tasks
from omni.core import audit
from omni.core.errors import InvalidTransition

from .. import models as m
from .. import permissions as perms
from ..settings import as_int
from .common import actor_or_none, notify, require

SOURCE = "ohs.action"


@transaction.atomic
def add_action(*, actor, entity_id: int, title: str, kind: str = "corrective", owner_id: int | None = None,
               due_on: dt.date | None = None, incident: m.Incident | None = None, hazard: m.Hazard | None = None,
               inspection: m.Inspection | None = None) -> m.Action:
    """A09 — RG12: an action comes from an incident, a hazard or an inspection; its task is created at once."""
    require(actor, perms.MANAGE, entity_id)
    if owner_id is not None:
        from omni.core.models import Assignment
        if not Assignment.objects.filter(user_id=owner_id, position__unit__entity_id=entity_id).exists():
            raise ValidationError({"owner_id": _("This person does not work in the entity.")})
    origins = [o for o in (incident, hazard, inspection) if o is not None]
    if len(origins) != 1 or origins[0].entity_id != entity_id:
        raise ValidationError({"origin": _("An action comes from one incident, hazard or inspection.")})
    if incident is not None and not incident.is_open:
        raise InvalidTransition(incident.status, "add_action")
    if kind not in m.Action.Kind.values:
        raise ValidationError({"kind": _("Unknown value.")})
    if not (title or "").strip():
        raise ValidationError({"title": _("This field is required.")})
    today = timezone.localdate()
    due_on = due_on or today + dt.timedelta(days=as_int("actions.default_days", entity_id))
    if due_on < today:
        raise ValidationError({"due_on": _("The date is in the past.")})
    a = m.Action.objects.create(entity_id=entity_id, kind=kind, title=title.strip(), incident=incident,
                                hazard=hazard, inspection=inspection, owner_id=owner_id, due_on=due_on,
                                created_by=actor_or_none(actor))
    origin = incident.number if incident else (inspection.number if inspection else hazard.activity[:40])
    task = tasks.create_task(actor=actor, entity_id=entity_id, title=f"[SST {origin}] {a.title}"[:200],
                             description=_("Corrective or preventive action of the OHS module."), due_on=due_on,
                             assignee_id=owner_id, source=(SOURCE, str(a.pk), a.title[:120]), system=True)
    a.task_id = task.pk
    a.save(update_fields=["task_id"])
    if incident is not None and incident.status in (m.Incident.Status.REPORTED, m.Incident.Status.INVESTIGATING):
        incident.status = m.Incident.Status.ACTIONS
        incident.save(update_fields=["status", "updated_at"])
    audit.log(actor=actor, action="ohs.action_added", obj=a, data={"task": str(task.pk)})
    if owner_id:
        notify("N06", entity_id=entity_id, title=_("OHS action for you: %(t)s") % {"t": a.title},
               recipients={owner_id}, link="/tasks", actor=actor)
    return a


def sync_from_task(task_id, status: str) -> m.Action | None:
    """RG13 — the action follows its task: done, cancelled or reopened."""
    a = m.Action.objects.filter(task_id=task_id).first()
    if a is None:
        return None
    new = {Task.Status.DONE: m.Action.Status.DONE, Task.Status.CANCELLED: m.Action.Status.CANCELLED}.get(
        status, m.Action.Status.OPEN)
    if a.status != new:
        a.status = new
        a.done_on = timezone.localdate() if new == m.Action.Status.DONE else None
        a.save(update_fields=["status", "done_on", "updated_at"])
    return a


def overdue(entity_id: int) -> list[m.Action]:
    return list(m.Action.objects.filter(entity_id=entity_id, status="open", due_on__lt=timezone.localdate()))
