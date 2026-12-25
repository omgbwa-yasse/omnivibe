"""Rights, scope and notifications shared by the services of module 129."""
from __future__ import annotations

from modules.hr import interface as hr
from modules.hr.models import Employee
from omni.core.activation import ensure_enabled, is_enabled
from omni.core.models import Grant
from omni.core.permissions import PermissionDenied, has_perm

from .. import events
from .. import permissions as perms


def actor_or_none(actor):
    return actor if getattr(actor, "pk", None) else None


def can(actor, permission: str, entity_id: int, unit_id: int | None = None) -> bool:
    if actor is None:
        return True                                      # scheduled tasks and event handlers
    if getattr(actor, "is_superuser", False):
        return True
    return has_perm(actor, permission, entity_id=entity_id, unit_id=unit_id)


def require(actor, permission: str, entity_id: int, unit_id: int | None = None) -> None:
    ensure_enabled("training", entity_id)
    if not can(actor, permission, entity_id, unit_id):
        raise PermissionDenied(permission)


def has_any(actor, permission: str, entity_id: int) -> bool:
    """`permission` somewhere in the entity (entity or unit grant): opens the screens to unit managers."""
    if actor is None or getattr(actor, "is_superuser", False):
        return True
    from omni.core.permissions import scopes
    if not is_enabled("training", entity_id):
        return False
    return any(sc.entity_id == entity_id and not sc.deny for sc in scopes(actor, permission))


def require_any(actor, permission: str, entity_id: int) -> None:
    ensure_enabled("training", entity_id)
    if not has_any(actor, permission, entity_id):
        raise PermissionDenied(permission)


def is_self(actor, employee: Employee) -> bool:
    return bool(actor is not None and employee.user_id and employee.user_id == getattr(actor, "pk", None))


def is_officer(actor, entity_id: int) -> bool:
    return can(actor, perms.MANAGE, entity_id)


def can_on(actor, permission: str, employee: Employee) -> bool:
    """`permission` on the employee: entity grant, unit grant or HR delegated scope (manager)."""
    if actor is None or getattr(actor, "is_superuser", False):
        return True
    return hr.can_on_employee(actor, permission, employee)


def can_see(actor, employee: Employee) -> bool:
    return is_self(actor, employee) or can_on(actor, perms.VIEW, employee) or is_officer(actor, employee.entity_id)


def require_on(actor, permission: str, employee: Employee) -> None:
    ensure_enabled("training", employee.entity_id)
    if not (is_officer(actor, employee.entity_id) or can_on(actor, permission, employee)):
        raise PermissionDenied(permission)


def holders(entity_id: int, permission: str) -> set[int]:
    from omni.core.models import Assignment
    positions = Grant.objects.filter(permission=permission, deny=False,
                                     position__unit__entity_id=entity_id).values("position_id")
    return set(Assignment.objects.filter(position_id__in=positions).values_list("user_id", flat=True))


def officers(entity_id: int) -> set[int]:
    return holders(entity_id, perms.MANAGE)


def managers(employee: Employee) -> set[int]:
    return hr.line_managers(employee)


def notify(code: str, *, entity_id: int, title: str, recipients: set[int], link: str = "/training", actor=None,
           **extra) -> None:
    """N01–N07: one `training.alert` event, delivered by module 5 when installed."""
    recipients = {r for r in recipients if r and r != getattr(actor, "pk", None)}
    if recipients:
        events.emit(events.ALERT, code=code, title=title, recipient_ids=sorted(recipients), link=link,
                    entity_id=entity_id, **extra)
