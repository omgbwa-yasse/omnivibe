"""F14 — recall: corrected inputs of a closed period, recomputed with the rules of that period; the difference of
each earning or deduction is carried by the open period (contributions and taxes are recomputed there)."""
from __future__ import annotations

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from modules.hr.models import Employee
from omni.core import audit

from .. import permissions as perms
from ..models import PayItem, PayPeriod, Recall, VariableElement
from .common import actor_or_none, require
from .engine import _inputs, compute
from .period import current_period

CARRIED = (PayItem.Kind.EARNING, PayItem.Kind.DEDUCTION)


@transaction.atomic
def create_recall(*, actor, employee: Employee, origin: PayPeriod, changes: list[dict], reason: str) -> Recall:
    """`changes`: [{item_code, quantity?, rate?, amount?}] replacing the inputs of those items in `origin`."""
    require(actor, perms.RECALL, employee.entity_id)
    if origin.status != PayPeriod.Status.CLOSED:
        raise ValidationError({"__all__": [_("A recall concerns a closed period; correct an open one directly.")]})
    target = current_period(employee.entity_id)
    if target is None or target.status not in (PayPeriod.Status.OPEN, PayPeriod.Status.CALCULATED):
        raise ValidationError({"__all__": [_("Open the next period to carry the recall.")]})
    if not reason.strip():
        raise ValidationError({"reason": [_("A reason is required.")]})
    slip = origin.payslips.filter(employee=employee).first()
    if slip is None:
        raise ValidationError({"__all__": [_("No payslip of this employee in that period.")]})
    items = {i.code: i for i in PayItem.objects.filter(entity_id=employee.entity_id)}
    inputs, _r = _inputs(employee, origin)
    overrides = {}
    for ch in changes:
        item = items.get(str(ch.get("item_code", "")).upper())
        if item is None or item.kind not in CARRIED:
            msg = _("Unknown or not recallable item: %(c)s") % {"c": ch.get("item_code")}
            raise ValidationError({"changes": [msg]})
        row = dict(inputs.get(item.pk, {"quantity": None, "rate": None, "amount": None}))
        for k in ("quantity", "rate", "amount"):
            if ch.get(k) not in (None, ""):
                row[k] = Decimal(str(ch[k]))
        overrides[item.pk] = row
    redone = compute(employee, origin, overrides=overrides)
    if redone is None:
        raise ValidationError({"__all__": [_("The employee had no contract in force in that period.")]})
    before: dict[str, Decimal] = {}
    for ln in slip.lines.filter(kind__in=CARRIED):
        if "recall" in ln.trace:
            continue
        before[ln.code] = before.get(ln.code, Decimal("0")) + ln.amount
    after: dict[str, Decimal] = {}
    for ln in redone.lines:
        if ln.item.kind in CARRIED and "recall" not in ln.trace:
            after[ln.item.code] = after.get(ln.item.code, Decimal("0")) + ln.amount
    diffs = {c: after.get(c, Decimal("0")) - before.get(c, Decimal("0")) for c in set(before) | set(after)}
    diffs = {c: d for c, d in diffs.items() if d}
    if not diffs:
        raise ValidationError({"__all__": [_("These changes make no difference to the payslip.")]})
    recall = Recall.objects.create(entity_id=employee.entity_id, employee=employee, origin=origin, target=target,
                                   reason=reason[:255], differences={c: str(d) for c, d in diffs.items()},
                                   created_by=actor_or_none(actor))
    VariableElement.objects.bulk_create(VariableElement(
        entity_id=employee.entity_id, period=target, employee=employee, item=items[c], amount=d,
        source=VariableElement.Source.RECALL, recall=recall, note=f"{origin} — {reason}"[:255])
        for c, d in diffs.items())
    audit.log(actor=actor, action="payroll.recall", obj=employee, data={"origin": str(origin), **recall.differences})
    return recall
