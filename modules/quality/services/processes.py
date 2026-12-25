"""Processes, objectives and measurements (F01, F02 — A13)."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils.translation import gettext as _

from omni.core.activation import ensure_enabled
from omni.core.models import Unit
from omni.core.permissions import PermissionDenied, ensure_perm, entity_members, has_perm

from .. import permissions as perms
from ..models import ObjectiveMeasurement, Process, QualityObjective
from ._common import log, required, save

PROCESS_FIELDS = ("code", "name", "kind", "owner_id", "unit_id", "purpose", "inputs", "outputs", "is_active")


def _check_process(entity_id: int, data: dict) -> None:
    if data.get("kind") and data["kind"] not in Process.Kind.values:
        raise ValidationError({"kind": [_("Unknown kind.")]})
    if data.get("owner_id") and data["owner_id"] not in {u.pk for u in entity_members(entity_id)}:
        raise ValidationError({"owner_id": [_("Choose a member of the entity.")]})
    if data.get("unit_id") and not Unit.objects.filter(pk=data["unit_id"], entity_id=entity_id).exists():
        raise ValidationError({"unit_id": [_("Choose a unit of the entity.")]})


@transaction.atomic
def create_process(*, actor, entity_id: int, code: str, name: str, **fields) -> Process:
    ensure_enabled("quality", entity_id)
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    data = {k: v for k, v in fields.items() if k in PROCESS_FIELDS}
    _check_process(entity_id, data)
    try:
        with transaction.atomic():
            p = Process.objects.create(entity_id=entity_id, code=required(code, "code", _("Give a code.")).upper(),
                                       name=required(name, "name", _("Give a name.")), created_by=actor,
                                       updated_by=actor, **data)
    except IntegrityError:
        raise ValidationError({"code": [_("This code is already used.")]}) from None
    log(p, actor, "quality.process_created", code=p.code)
    return p


@transaction.atomic
def update_process(*, actor, process: Process, changes: dict) -> Process:
    p = Process.objects.select_for_update().get(pk=process.pk)
    ensure_perm(actor, perms.MANAGE, entity_id=p.entity_id)
    changes = {k: v for k, v in changes.items() if k in PROCESS_FIELDS and k != "code"}
    _check_process(p.entity_id, changes)
    for k, v in changes.items():
        setattr(p, k, v)
    save(p, actor, list(changes))
    log(p, actor, "quality.process_updated", fields=sorted(changes))
    return p


@transaction.atomic
def create_objective(*, actor, process: Process, title: str, target, direction: str = "up",
                     frequency: str = "monthly", unit_label: str = "",
                     due_on: dt.date | None = None) -> QualityObjective:
    """F02 — the process owner or a quality manager."""
    if process.owner_id != actor.pk:
        ensure_perm(actor, perms.MANAGE, entity_id=process.entity_id)
    if direction not in QualityObjective.Direction.values:
        raise ValidationError({"direction": [_("Unknown direction.")]})
    if frequency not in QualityObjective.Frequency.values:
        raise ValidationError({"frequency": [_("Unknown frequency.")]})
    o = QualityObjective(entity_id=process.entity_id, process=process,
                         title=required(title, "title", _("Give a title.")),
                         target=target, direction=direction, frequency=frequency, unit_label=unit_label,
                         due_on=due_on, created_by=actor, updated_by=actor)
    o.full_clean(exclude=["entity", "created_by", "updated_by", "process"])
    o.save()
    log(o, actor, "quality.objective_created", process=process.code)
    return o


@transaction.atomic
def record_measurement(*, actor, objective: QualityObjective, period_end: dt.date, value,
                       comment: str = "") -> ObjectiveMeasurement:
    """F02 — one value per period; recording again the same period corrects it (audited)."""
    p = objective.process
    if p.owner_id != actor.pk and not has_perm(actor, perms.MANAGE, entity_id=objective.entity_id):
        raise PermissionDenied(perms.MANAGE)
    if not objective.is_active:
        raise ValidationError({"__all__": [_("This objective is archived.")]})
    m, created = ObjectiveMeasurement.objects.update_or_create(
        objective=objective, period_end=period_end,
        defaults={"entity_id": objective.entity_id, "value": value, "comment": comment, "updated_by": actor})
    if created:
        m.created_by = actor
        m.save(update_fields=["created_by"])
    log(m, actor, "quality.measurement_recorded", objective=objective.title, value=str(value),
        period_end=period_end.isoformat(), corrected=not created)
    return m
