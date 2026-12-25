"""Rights, scope and notifications shared by the services of module 32."""
from __future__ import annotations

from modules.hr import interface as hr
from modules.hr.models import Employee
from omni.core.activation import ensure_enabled
from omni.core.models import Grant
from omni.core.permissions import PermissionDenied, has_perm

from .. import events


def actor_or_none(actor):
    return actor if getattr(actor, "pk", None) else None


def can(actor, permission: str, entity_id: int, unit_id: int | None = None) -> bool:
    if actor is None:
        return True                                      # scheduled tasks and event handlers
    if getattr(actor, "is_superuser", False):
        return True
    return has_perm(actor, permission, entity_id=entity_id, unit_id=unit_id)


def require(actor, permission: str, entity_id: int, unit_id: int | None = None) -> None:
    ensure_enabled("payroll", entity_id)
    if not can(actor, permission, entity_id, unit_id):
        raise PermissionDenied(permission)


def can_see(actor, employee: Employee) -> bool:
    """`payroll.view` on the employee (unit or entity grant, HR delegated scope), or the employee himself."""
    if actor is None or getattr(actor, "is_superuser", False):
        return True
    if employee.user_id and employee.user_id == actor.pk:
        return True
    return hr.can_on_employee(actor, "payroll.view", employee)


def holders(entity_id: int, permission: str) -> set[int]:
    """Users holding `permission` in the entity (recipients of N02, N03, N05, N06)."""
    from omni.core.models import Assignment
    positions = Grant.objects.filter(permission=permission, deny=False,
                                     position__unit__entity_id=entity_id).values("position_id")
    return set(Assignment.objects.filter(position_id__in=positions).values_list("user_id", flat=True))


def notify(code: str, *, entity_id: int, title: str, recipients: set[int], link: str = "/payroll", actor=None,
           **extra) -> None:
    """N01–N06: one `payroll.alert` event, delivered by module 5 when installed."""
    recipients = {r for r in recipients if r and r != getattr(actor, "pk", None)}
    if recipients:
        events.emit(events.ALERT, code=code, title=title, recipient_ids=sorted(recipients), link=link,
                    entity_id=entity_id, **extra)
