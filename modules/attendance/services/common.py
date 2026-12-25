"""Shared helpers of module 33: rights on an employee, period lock, notifications."""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

from modules.hr import interface as hr
from modules.hr.models import Employee
from omni.core.activation import ensure_enabled
from omni.core.permissions import PermissionDenied

from .. import events

FULL_DAY = 0


def actor_or_none(actor):
    return actor if getattr(actor, "is_authenticated", False) else None


def is_self(actor, employee: Employee) -> bool:
    return bool(employee.user_id) and getattr(actor, "pk", None) == employee.user_id


def can(actor, permission: str, employee: Employee) -> bool:
    if getattr(actor, "is_superuser", False):
        return True
    return bool(actor and getattr(actor, "is_authenticated", False)) and hr.can_on_employee(actor, permission,
                                                                                         employee)


def require(actor, permission: str, employee: Employee, *, allow_self: bool = False, system: bool = False) -> None:
    ensure_enabled("attendance", employee.entity_id)
    if system or (allow_self and is_self(actor, employee)) or can(actor, permission, employee):
        return
    raise PermissionDenied(permission)


def require_entity(actor, permission: str, entity_id: int) -> None:
    from omni.core.permissions import has_perm
    ensure_enabled("attendance", entity_id)
    if not (getattr(actor, "is_superuser", False) or has_perm(actor, permission, entity_id=entity_id, unit_id=None)):
        raise PermissionDenied(permission)


def not_self(actor, employee: Employee, code: str) -> None:
    """SoD1 / SoD2: nobody settles their own time or approves their own request."""
    if is_self(actor, employee) and not getattr(actor, "is_superuser", False):
        raise ValidationError({"__all__": [_("%(code)s: you cannot decide on your own file.") % {"code": code}]})


def ensure_open(employee: Employee, day) -> None:
    """RG11 / RG26: a closed period is never modified; corrections become regularizations."""
    from .period import is_closed
    if is_closed(employee.entity_id, day):
        raise ValidationError({"__all__": [_("The period of %(day)s is closed: record a regularization.")
                                           % {"day": day}]})


def notify(code: str, employee: Employee, *, title: str, recipients: set[int], link: str = "/attendance",
           actor=None, **extra) -> None:
    """N01–N12: one `attendance.alert` event, delivered by module 5 when installed."""
    recipients = {r for r in recipients if r and r != getattr(actor, "pk", None)}
    if not recipients:
        return
    events.emit(events.ALERT, code=code, title=title, recipient_ids=sorted(recipients), link=link,
                employee_id=str(employee.pk), entity_id=employee.entity_id, **extra)
