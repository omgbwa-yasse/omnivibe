"""SD07 — overtime approval (F14, RG29) and time bank (F15, P20, P25)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.errors import InvalidTransition

from .. import permissions as perms
from ..models import AbsenceType, BalanceMovement, OvertimeEntry
from ..settings import as_bool, as_int
from .balance import balance_for, figures, move
from .common import actor_or_none, ensure_open, not_self, require

E = OvertimeEntry.Status


@transaction.atomic
def decide(*, actor, entry: OvertimeEntry, decision: str, note: str = "") -> OvertimeEntry:
    """approve | reject | bank (approved and credited to the time bank instead of being paid)."""
    require(actor, perms.APPROVE, entry.employee)
    not_self(actor, entry.employee, "SoD2")
    if entry.status != E.PROPOSED:
        raise InvalidTransition(entry.status, decision)
    ensure_open(entry.employee, entry.date)
    if decision == "reject" and not note.strip():
        raise ValidationError({"note": [_("Give the reason of the refusal.")]})
    if decision == "bank":
        if not as_bool("overtime.bank_enabled", entry.entity_id):
            raise ValidationError({"__all__": [_("The time bank is not enabled.")]})
        rec = AbsenceType.objects.filter(entity_id=entry.entity_id, unit="hour", deducts_balance=True,
                                         is_active=True).first()
        if rec is None:
            raise ValidationError({"__all__": [_("Create an hourly absence type with a balance (time off).")]})
        bal = balance_for(entry.employee, rec, entry.date)
        hours = (Decimal(entry.minutes) / 60).quantize(Decimal("0.01"))
        if figures(bal)["balance"] + hours > as_int("overtime.bank_cap_hours", entry.entity_id):
            raise ValidationError({"__all__": [_("Time bank cap reached.")]})
        move(bal, BalanceMovement.Kind.BANKED, hours, entry.date, reason=str(entry.date), actor=actor,
             key=f"bank-{entry.pk}")
        entry.status = E.BANKED
    elif decision == "approve":
        entry.status = E.APPROVED
    elif decision == "reject":
        entry.status = E.REJECTED
    else:
        raise ValidationError({"decision": [_("Unknown decision.")]})
    entry.decided_by, entry.decided_at, entry.note = actor_or_none(actor), timezone.now(), note
    entry.save(update_fields=["status", "decided_by", "decided_at", "note", "updated_at"])
    return entry


def weekly_warning(entry: OvertimeEntry) -> str | None:
    """P24 — approved overtime of the week above the cap (warning only)."""
    monday = entry.date - dt.timedelta(days=entry.date.weekday())
    total = OvertimeEntry.objects.filter(employee=entry.employee, date__gte=monday,
                                         date__lte=monday + dt.timedelta(days=6),
                                         status__in=[E.APPROVED, E.BANKED, E.PROPOSED]).aggregate(
        s=Sum("minutes"))["s"] or 0
    cap = as_int("overtime.weekly_cap_hours", entry.entity_id)
    if cap and total > cap * 60:
        return _("Weekly overtime above %(h)s h.") % {"h": cap}
    return None
