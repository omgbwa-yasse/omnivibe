"""Rights, scope and notifications shared by the services of module 78."""
from __future__ import annotations

from django.utils.translation import gettext as _

from modules.hr import interface as hr
from modules.hr.models import Employee
from omni.core.activation import ensure_enabled
from omni.core.permissions import PermissionDenied, has_perm

from .. import events


def actor_or_none(actor):
    return actor if getattr(actor, "pk", None) else None


def is_self(actor, employee: Employee) -> bool:
    return bool(getattr(actor, "pk", None)) and employee.user_id == actor.pk


def can_unit(actor, permission: str, entity_id: int, unit_id: int | None) -> bool:
    if actor is None:
        return True                                      # scheduled tasks and event handlers
    if getattr(actor, "is_superuser", False):
        return True
    return has_perm(actor, permission, entity_id=entity_id, unit_id=unit_id)


def require_unit(actor, permission: str, entity_id: int, unit_id: int | None) -> None:
    ensure_enabled("shifts", entity_id)
    if not can_unit(actor, permission, entity_id, unit_id):
        raise PermissionDenied(permission)


def require_entity(actor, permission: str, entity_id: int) -> None:
    require_unit(actor, permission, entity_id, None)


def notify(code: str, *, entity_id: int, title: str, recipients: set[int], link: str = "/shifts", actor=None,
           **extra) -> None:
    """N01–N05: one `shifts.alert` event, delivered by module 5 when installed."""
    recipients = {r for r in recipients if r and r != getattr(actor, "pk", None)}
    if recipients:
        events.emit(events.ALERT, code=code, title=title, recipient_ids=sorted(recipients), link=link,
                    entity_id=entity_id, **extra)


def managers_of(employee: Employee, permission: str) -> set[int]:
    return hr.hr_officers(employee, permission) | hr.line_managers(employee)


__all__ = ["_"]
