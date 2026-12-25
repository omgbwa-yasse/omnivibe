"""Module 1 Organisations — organisation chart services (F01 units, F02 positions, F03 assignments, F04 entity).

Every write: permission check, business rules (RG01–RG08), audit line, event after commit.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.models import Assignment, Entity, Position, Unit
from omni.core.permissions import PermissionDenied, ensure_perm
from omni.events import bus

from . import permissions as P
from .settings import max_interim_days

_UNSET: Any = object()


def _emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))


def _active_assignments(qs=None):
    today = timezone.localdate()
    qs = Assignment.objects.all() if qs is None else qs
    return qs.filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today))


def _invalid(field: str, msg: str) -> ValidationError:
    return ValidationError({field: [msg]})


# ---- F01 Units -------------------------------------------------------------------------------

def _check_parent(unit_entity_id: int, parent: Unit | None, unit: Unit | None = None) -> None:
    if parent is None:
        return
    if parent.entity_id != unit_entity_id:
        raise _invalid("parent_id", _("The parent unit belongs to another entity."))          # RG01
    if not parent.is_active:
        raise _invalid("parent_id", _("The parent unit is archived."))
    node: Unit | None = parent
    while node is not None and unit is not None:                                              # RG02
        if node.pk == unit.pk:
            raise _invalid("parent_id", _("A unit cannot be placed under itself or one of its sub-units."))
        node = node.parent


@transaction.atomic
def create_unit(*, actor, entity_id: int, name: str, code: str = "", parent_id: int | None = None) -> Unit:
    """F01.1 — create a unit, at the root or under a parent unit."""
    ensure_perm(actor, P.MANAGE, entity_id=entity_id)
    parent = Unit.objects.filter(pk=parent_id).first() if parent_id else None
    if parent_id and parent is None:
        raise _invalid("parent_id", _("Unknown unit."))
    _check_parent(entity_id, parent)
    unit = Unit(entity_id=entity_id, parent=parent, name=name.strip(), code=code.strip())
    unit.full_clean()
    unit.save()
    audit.log(actor=actor, action="org.unit_created", obj=unit, data={"name": unit.name, "parent": parent_id})
    _emit("org.unit_created", unit_id=unit.pk, entity_id=entity_id)
    return unit


@transaction.atomic
def update_unit(*, actor, unit: Unit, name: str | None = None, code: str | None = None,
                parent_id: int | None = _UNSET) -> Unit:
    """F01.2 / F01.3 — rename or move a unit (RG01, RG02)."""
    ensure_perm(actor, P.MANAGE, entity_id=unit.entity_id)
    before = {"name": unit.name, "code": unit.code, "parent": unit.parent_id}
    if name is not None:
        unit.name = name.strip()
    if code is not None:
        unit.code = code.strip()
    if parent_id is not _UNSET:
        parent = Unit.objects.filter(pk=parent_id).first() if parent_id else None
        if parent_id and parent is None:
            raise _invalid("parent_id", _("Unknown unit."))
        _check_parent(unit.entity_id, parent, unit)
        unit.parent = parent
    unit.full_clean()
    unit.save()
    after = {"name": unit.name, "code": unit.code, "parent": unit.parent_id}
    changes = {k: [before[k], after[k]] for k in before if before[k] != after[k]}
    if changes:
        audit.log(actor=actor, action="org.unit_updated", obj=unit, data=changes)
        _emit("org.unit_updated", unit_id=unit.pk, entity_id=unit.entity_id, changes=list(changes))
    return unit


@transaction.atomic
def archive_unit(*, actor, unit: Unit) -> Unit:
    """F01.4 — archive a unit and its positions. RG03: no active sub-unit, no position held."""
    ensure_perm(actor, P.MANAGE, entity_id=unit.entity_id)
    if not unit.is_active:
        return unit
    if Unit.objects.filter(parent=unit, is_active=True).exists():
        raise _invalid("__all__", _("Archive or move its sub-units first."))
    if _active_assignments(Assignment.objects.filter(position__unit=unit)).exists():
        raise _invalid("__all__", _("Positions of this unit are still held: end the assignments first."))
    unit.is_active = False
    unit.save(update_fields=["is_active"])
    Position.objects.filter(unit=unit).update(is_active=False)
    audit.log(actor=actor, action="org.unit_archived", obj=unit)
    _emit("org.unit_archived", unit_id=unit.pk, entity_id=unit.entity_id)
    return unit


@transaction.atomic
def restore_unit(*, actor, unit: Unit) -> Unit:
    """F01.5 — restore an archived unit (its parent must be active). Positions stay archived."""
    ensure_perm(actor, P.MANAGE, entity_id=unit.entity_id)
    if unit.parent_id is not None and Unit.objects.filter(pk=unit.parent_id, is_active=False).exists():
        raise _invalid("parent_id", _("Restore the parent unit first."))
    unit.is_active = True
    unit.save(update_fields=["is_active"])
    audit.log(actor=actor, action="org.unit_restored", obj=unit)
    _emit("org.unit_restored", unit_id=unit.pk, entity_id=unit.entity_id)
    return unit


# ---- F02 Positions ---------------------------------------------------------------------------

@transaction.atomic
def create_position(*, actor, unit: Unit, title: str) -> Position:
    """F02.1 — create a position in an active unit."""
    ensure_perm(actor, P.MANAGE, entity_id=unit.entity_id)
    if not unit.is_active:
        raise _invalid("unit_id", _("The unit is archived."))
    pos = Position(unit=unit, title=title.strip())
    pos.full_clean()
    pos.save()
    audit.log(actor=actor, action="org.position_created", obj=pos, data={"title": pos.title, "unit": unit.pk})
    _emit("org.position_created", position_id=pos.pk, unit_id=unit.pk, entity_id=unit.entity_id)
    return pos


@transaction.atomic
def rename_position(*, actor, position: Position, title: str) -> Position:
    """F02.2."""
    ensure_perm(actor, P.MANAGE, entity_id=position.unit.entity_id)
    before = position.title
    position.title = title.strip()
    position.full_clean()
    position.save(update_fields=["title"])
    audit.log(actor=actor, action="org.position_renamed", obj=position, data={"title": [before, position.title]})
    return position


@transaction.atomic
def archive_position(*, actor, position: Position) -> Position:
    """F02.3 — RG04: a held position cannot be archived."""
    ensure_perm(actor, P.MANAGE, entity_id=position.unit.entity_id)
    if _active_assignments(position.assignments.all()).exists():
        raise _invalid("__all__", _("This position is held: end the assignments first."))
    position.is_active = False
    position.save(update_fields=["is_active"])
    audit.log(actor=actor, action="org.position_archived", obj=position)
    _emit("org.position_archived", position_id=position.pk, entity_id=position.unit.entity_id)
    return position


@transaction.atomic
def restore_position(*, actor, position: Position) -> Position:
    ensure_perm(actor, P.MANAGE, entity_id=position.unit.entity_id)
    if not position.unit.is_active:
        raise _invalid("unit_id", _("The unit is archived."))
    position.is_active = True
    position.save(update_fields=["is_active"])
    audit.log(actor=actor, action="org.position_restored", obj=position)
    _emit("org.position_restored", position_id=position.pk, entity_id=position.unit.entity_id)
    return position


# ---- F03 Assignments -------------------------------------------------------------------------

@transaction.atomic
def assign(*, actor, position: Position, user, starts_on: dt.date | None = None, ends_on: dt.date | None = None,
           kind: str = Assignment.Kind.REGULAR, note: str = "") -> Assignment:
    """F03.1 / F03.2 — assign a person to a position, or name an interim holder.

    RG05 an interim has an end date, at most P01 days after its start;
    RG06 no overlapping assignment of the same person to the same position;
    RG07 nobody assigns themselves (installation administrators excepted);
    RG08 the position and the person are active.
    """
    entity_id = position.unit.entity_id
    ensure_perm(actor, P.ASSIGN, entity_id=entity_id)
    if user.pk == actor.pk and not actor.is_superuser:
        raise PermissionDenied("organizations.assign_self")
    if not position.is_active:
        raise _invalid("position_id", _("The position is archived."))
    if not user.is_active:
        raise _invalid("user_id", _("This account is deactivated."))
    if kind not in Assignment.Kind.values:
        raise _invalid("kind", _("Unknown kind."))
    starts_on = starts_on or timezone.localdate()
    if ends_on and ends_on < starts_on:
        raise _invalid("ends_on", _("The end date is before the start date."))
    if kind == Assignment.Kind.INTERIM:
        if not ends_on:
            raise _invalid("ends_on", _("An interim needs an end date."))
        limit = max_interim_days(entity_id)
        if (ends_on - starts_on).days > limit:
            raise _invalid("ends_on", _("An interim lasts at most %(days)s days.") % {"days": limit})
    overlap = Assignment.objects.filter(user=user, position=position).filter(
        Q(ends_on__isnull=True) | Q(ends_on__gte=starts_on))
    if ends_on:
        overlap = overlap.filter(starts_on__lte=ends_on)
    if overlap.exists():
        raise _invalid("user_id", _("This person already holds this position over this period."))
    a = Assignment.objects.create(user=user, position=position, starts_on=starts_on, ends_on=ends_on, kind=kind,
                                  note=note.strip()[:300],
                                  delegated_by=actor if kind == Assignment.Kind.INTERIM else None)
    audit.log(actor=actor, action="org.assignment_started", obj=position,
              data={"assignment": a.pk, "user": user.pk, "kind": kind, "starts_on": str(starts_on),
                    "ends_on": str(ends_on) if ends_on else None})
    _emit("org.assignment_started", assignment_id=a.pk, user_id=user.pk, position_id=position.pk,
          entity_id=entity_id, kind=kind)
    return a


@transaction.atomic
def end_assignment(*, actor, assignment: Assignment, ends_on: dt.date | None = None) -> Assignment:
    """F03.3 — end an assignment; the rights carried by the position fall at the end date."""
    entity_id = assignment.position.unit.entity_id
    ensure_perm(actor, P.ASSIGN, entity_id=entity_id)
    ends_on = ends_on or timezone.localdate()
    if ends_on < assignment.starts_on:
        ends_on = assignment.starts_on   # future assignment cancelled: ends the day it would start
    if assignment.ends_on is not None and assignment.ends_on < ends_on:
        raise _invalid("ends_on", _("This assignment has already ended."))
    assignment.ends_on = ends_on
    assignment.save(update_fields=["ends_on"])
    audit.log(actor=actor, action="org.assignment_ended", obj=assignment.position,
              data={"assignment": assignment.pk, "user": assignment.user_id, "ends_on": str(ends_on)})
    _emit("org.assignment_ended", assignment_id=assignment.pk, user_id=assignment.user_id,
          position_id=assignment.position_id, entity_id=entity_id)
    return assignment


# ---- F04 Entity ------------------------------------------------------------------------------

ENTITY_FIELDS = ("name", "code", "country", "currency", "country_pack")


@transaction.atomic
def update_entity(*, actor, entity: Entity, **fields) -> Entity:
    """F04 — edit the identity of an entity (installation administrators)."""
    if not getattr(actor, "is_superuser", False):
        raise PermissionDenied("omni.manage_entities")
    unknown = set(fields) - set(ENTITY_FIELDS)
    if unknown:
        raise _invalid("__all__", _("Unknown field: %(names)s") % {"names": ", ".join(sorted(unknown))})
    before = {k: getattr(entity, k) for k in fields}
    for k, v in fields.items():
        v = str(v or "").strip()
        setattr(entity, k, v.upper() if k in ("country", "currency") else v)
    entity.full_clean()
    entity.save()
    changes = {k: [before[k], getattr(entity, k)] for k in fields if before[k] != getattr(entity, k)}
    if changes:
        audit.log(actor=actor, action="org.entity_updated", obj=entity, data=changes)
        _emit("org.entity_updated", entity_id=entity.pk, changes=list(changes))
    return entity
