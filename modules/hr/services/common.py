"""Helpers shared by the services of module 31 (no business activity here)."""
from __future__ import annotations

from collections.abc import Iterable

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone

from omni.core.activation import ensure_enabled
from omni.core.models import Assignment, Unit
from omni.core.permissions import PermissionDenied

from .. import events
from .. import permissions as perms
from ..models import Employee, HrScope
from ..selectors import can, can_on


def actor_or_none(actor):
    return actor if getattr(actor, "is_authenticated", False) else None


def require(actor, permission: str, *, entity_id: int, unit_id: int | None = None, system: bool = False) -> None:
    ensure_enabled("hr", entity_id)
    if system:
        return
    if not can(actor, permission, entity_id=entity_id, unit_id=unit_id):
        raise PermissionDenied(permission)


def require_on(actor, permission: str, employee: Employee, *, system: bool = False) -> None:
    ensure_enabled("hr", employee.entity_id)
    if not system and not can_on(actor, permission, employee):
        raise PermissionDenied(permission)


def check_unit(entity_id: int, unit_id: int | None, field: str = "unit") -> None:
    if unit_id and not Unit.objects.filter(pk=unit_id, entity_id=entity_id).exists():
        raise ValidationError({field: ["Choose a unit of this entity."]})


def save(obj, actor, fields: Iterable[str]) -> None:
    obj.updated_by = actor_or_none(actor)
    obj.save(update_fields=[*fields, "updated_by", "updated_at"])


def separation_of_duties(author_id: int | None, actor, code: str) -> None:
    """SoD1 / SoD2: the author of a change does not approve it."""
    if author_id and getattr(actor, "pk", None) == author_id and not getattr(actor, "is_superuser", False):
        raise ValidationError({"__all__": [f"{code}: the author cannot approve their own request."]})


# ── Recipients of HR notifications (the module computes them; module 5 delivers) ────────────
def managers_of(employee: Employee) -> set[int]:
    """Holders of a position in the employee's unit who have hr.view_employee there (line managers)."""
    if not employee.unit_id:
        return set()
    today = timezone.localdate()
    from omni.core.models import Grant
    positions = Grant.objects.filter(permission=perms.VIEW, position__unit_id=employee.unit_id,
                                     deny=False).values("position_id")
    return set(Assignment.objects.filter(position_id__in=positions, starts_on__lte=today, user__is_active=True)
               .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today)).values_list("user_id", flat=True))


def hr_officers_of(employee: Employee, permission: str = perms.ADD_CONTRACT) -> set[int]:
    """Users holding `permission` on the employee's entity or unit, plus delegated officers of the unit."""
    from omni.core.models import Grant
    today = timezone.localdate()
    grants = Grant.objects.filter(permission=permission, deny=False).filter(
        Q(position__unit__entity_id=employee.entity_id, scope="entity")
        | Q(position__unit_id=employee.unit_id, scope="unit"))
    users = set(Assignment.objects.filter(position_id__in=grants.values("position_id"), starts_on__lte=today,
                                          user__is_active=True)
                .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today)).values_list("user_id", flat=True))
    users |= set(Grant.objects.filter(permission=permission, deny=False, user__isnull=False,
                                      entity_id=employee.entity_id).values_list("user_id", flat=True))
    if employee.unit_id:
        users |= set(HrScope.objects.filter(entity_id=employee.entity_id, unit_id=employee.unit_id)
                     .values_list("user_id", flat=True))
    return users


def notify(code: str, employee: Employee, *, title: str, recipients: set[int], link: str = "",
           actor=None, **extra) -> None:
    """N01–N13: one `hr.alert` event; module 5 (Notifications) delivers it if installed."""
    recipients = {r for r in recipients if r and r != getattr(actor, "pk", None)}
    if not recipients:
        return
    events.emit(events.ALERT, **events.employee_payload(employee, actor, code=code, title=title,
                                                         recipient_ids=sorted(recipients),
                                                         link=link or f"/hr/employees/{employee.pk}", **extra))
