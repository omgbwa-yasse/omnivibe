"""F09 — personal protective equipment: issue, acknowledgement, renewal, return."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr.models import Employee
from omni.core import audit
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

from .. import models as m
from .. import permissions as perms
from .common import actor_or_none, require
from .references import add_months


@transaction.atomic
def issue(*, actor, employee: Employee, item: m.PpeItem, issued_on: dt.date | None = None, size: str = "",
          quantity: int = 1, note: str = "") -> m.PpeIssue:
    """A12 — RG14: active item of the entity, size from its list; renewal date from the item."""
    require(actor, perms.MANAGE, employee.entity_id)
    if item.entity_id != employee.entity_id or not item.is_active:
        raise ValidationError({"item_id": _("Unknown value.")})
    size = (size or "").strip()
    if item.sizes and size not in item.sizes:
        raise ValidationError({"size": _("Choose one of the sizes of this equipment.")})
    if quantity < 1 or quantity > 100:
        raise ValidationError({"quantity": _("Out of range.")})
    issued_on = issued_on or timezone.localdate()
    if issued_on > timezone.localdate():
        raise ValidationError({"issued_on": _("The date is in the future.")})
    x = m.PpeIssue.objects.create(entity_id=employee.entity_id, employee=employee, item=item, size=size,
                                  quantity=quantity, issued_on=issued_on, note=note,
                                  renew_on=add_months(issued_on, item.renewal_months) if item.renewal_months else None,
                                  created_by=actor_or_none(actor))
    audit.log(actor=actor, action="ohs.ppe_issued", obj=x, data={"item": item.code, "employee": str(employee.pk)})
    return x


@transaction.atomic
def acknowledge(*, actor, issue: m.PpeIssue) -> m.PpeIssue:
    """A13 — the employee (or the HSE manager for him) confirms receipt."""
    x = m.PpeIssue.objects.select_for_update().get(pk=issue.pk)
    own = x.employee.user_id and x.employee.user_id == getattr(actor, "pk", None)
    if not own:
        require(actor, perms.MANAGE, x.entity_id)
    if x.status != m.PpeIssue.Status.ISSUED:
        raise InvalidTransition(x.status, "acknowledge")
    x.acknowledged = True
    x.save(update_fields=["acknowledged", "updated_at"])
    audit.log(actor=actor, action="ohs.ppe_acknowledged", obj=x)
    return x


@transaction.atomic
def give_back(*, actor, issue: m.PpeIssue, lost: bool = False, note: str = "") -> m.PpeIssue:
    """A14 — returned or lost/worn out (closes the line; renewing = a new issue)."""
    x = m.PpeIssue.objects.select_for_update().get(pk=issue.pk)
    require(actor, perms.MANAGE, x.entity_id)
    if x.status != m.PpeIssue.Status.ISSUED:
        raise InvalidTransition(x.status, "return")
    x.status = m.PpeIssue.Status.LOST if lost else m.PpeIssue.Status.RETURNED
    x.returned_on = timezone.localdate()
    x.note = note or x.note
    x.save(update_fields=["status", "returned_on", "note", "updated_at"])
    audit.log(actor=actor, action="ohs.ppe_returned", obj=x, data={"lost": lost})
    return x


def renewals_due(entity_id: int, within: int) -> list[m.PpeIssue]:
    limit = timezone.localdate() + dt.timedelta(days=within)
    return list(m.PpeIssue.objects.filter(entity_id=entity_id, status="issued", renew_on__lte=limit)
                .select_related("employee", "item"))


def check_own(actor, employee: Employee) -> None:
    if not (employee.user_id and employee.user_id == getattr(actor, "pk", None)):
        raise PermissionDenied(perms.VIEW)
