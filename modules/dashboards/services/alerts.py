"""A07 — threshold alerts (F08)."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from omni import indicators
from omni.core import audit
from omni.core.permissions import PermissionDenied, ensure_perm, entity_members

from .. import permissions as perms
from ..models import IndicatorAlert, Period


@transaction.atomic
def create_alert(*, actor, entity_id: int, indicator: str, operator: str, threshold, period: str = "today",
                 recipient_ids: list[int] | None = None) -> IndicatorAlert:
    ensure_perm(actor, perms.ALERTS, entity_id=entity_id)
    try:
        ind = indicators.get(indicator)
    except indicators.UnknownIndicator:
        raise ValidationError({"indicator": [_("Unknown indicator.")]}) from None
    if not indicators.can_see(actor, ind, entity_id):
        raise PermissionDenied(ind.permission)
    if operator not in IndicatorAlert.Operator.values:
        raise ValidationError({"operator": [_("Unknown operator.")]})
    if period not in Period.values:
        raise ValidationError({"period": [_("Unknown period.")]})
    try:
        threshold = Decimal(str(threshold))
    except (InvalidOperation, TypeError):
        raise ValidationError({"threshold": [_("Give a number.")]}) from None
    members = {m.pk for m in entity_members(entity_id)}
    ids = set(recipient_ids or [actor.pk])
    if not ids <= members | {actor.pk}:
        raise ValidationError({"recipient_ids": [_("Recipients must belong to the entity.")]})
    a = IndicatorAlert.objects.create(entity_id=entity_id, owner=actor, indicator=indicator, operator=operator,
                                      threshold=threshold, period=period, created_by=actor, updated_by=actor)
    a.recipients.set(ids)
    audit.log(actor=actor, action="dashboards.alert_created", obj=a,
              data={"indicator": indicator, "operator": operator, "threshold": str(threshold)})
    return a


def _own(actor, alert: IndicatorAlert) -> None:
    if alert.owner_id != actor.pk:
        ensure_perm(actor, perms.ADMIN, entity_id=alert.entity_id)


@transaction.atomic
def set_alert_active(*, actor, alert: IndicatorAlert, active: bool) -> IndicatorAlert:
    _own(actor, alert)
    alert.is_active, alert.triggered, alert.updated_by = active, False, actor
    alert.save(update_fields=["is_active", "triggered", "updated_by", "updated_at"])
    return alert


@transaction.atomic
def delete_alert(*, actor, alert: IndicatorAlert) -> None:
    _own(actor, alert)
    audit.log(actor=actor, action="dashboards.alert_deleted", obj=alert, data={"indicator": alert.indicator})
    alert.delete()
