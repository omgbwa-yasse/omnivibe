"""F06 / F07 — fixed and variable elements: entry, change, deletion while the period is open, CSV import."""
from __future__ import annotations

import csv
import io
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from modules.hr.models import Employee
from omni.core import audit

from .. import permissions as perms
from ..models import FixedElement, PayItem, PayPeriod, VariableElement
from .common import actor_or_none, require

S = PayPeriod.Status
EDITABLE = (S.OPEN, S.CALCULATED)


def _period_editable(period: PayPeriod) -> None:
    if period.status not in EDITABLE:
        raise ValidationError({"__all__": [_("The period is validated or closed: no more changes (RG13).")]})


def _dec(value, field: str) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value).replace(",", ".").replace(" ", ""))
    except InvalidOperation:
        raise ValidationError({field: [_("Not a number.")]}) from None


@transaction.atomic
def add_variable(*, actor, period: PayPeriod, employee: Employee, item: PayItem, quantity=None, rate=None,
                 amount=None, note: str = "", source=VariableElement.Source.MANUAL) -> VariableElement:
    require(actor, perms.PREPARE, period.entity_id)
    _period_editable(period)
    if employee.entity_id != period.entity_id or item.entity_id != period.entity_id:
        raise ValidationError({"__all__": [_("Employee and item must belong to the entity.")]})
    q, r, a = _dec(quantity, "quantity"), _dec(rate, "rate"), _dec(amount, "amount")
    if q is None and a is None:
        raise ValidationError({"amount": [_("Enter a quantity or an amount.")]})
    v = VariableElement.objects.create(entity_id=period.entity_id, period=period, employee=employee, item=item,
                                       quantity=q, rate=r, amount=a, note=note[:255], source=source,
                                       created_by=actor_or_none(actor))
    audit.log(actor=actor, action="payroll.variable_added", obj=v, data={"item": item.code})
    return v


@transaction.atomic
def delete_variable(*, actor, variable: VariableElement) -> None:
    """Taken-over inputs (33, 78) and recalls are corrected at their source, not here."""
    require(actor, perms.PREPARE, variable.entity_id)
    _period_editable(variable.period)
    if variable.source not in (VariableElement.Source.MANUAL, VariableElement.Source.IMPORT):
        raise ValidationError({"__all__": [_("Correct this input at its source (time and leave, planning, recall).")]})
    audit.log(actor=actor, action="payroll.variable_deleted", obj=variable, data={"item": variable.item.code})
    variable.delete()


@transaction.atomic
def import_variables(*, actor, period: PayPeriod, content: str, dry_run: bool) -> dict:
    """S11 — CSV `matricule;rubrique;quantite;taux;montant[;note]`, simulation first; nothing written on errors."""
    require(actor, perms.PREPARE, period.entity_id)
    _period_editable(period)
    sample = content[:2000]
    delimiter = ";" if sample.count(";") >= sample.count(",") else ","
    rows = list(csv.reader(io.StringIO(content), delimiter=delimiter))
    if rows and rows[0] and rows[0][0].strip().lower() in ("matricule", "number"):
        rows = rows[1:]
    employees = {e.number: e for e in Employee.objects.filter(entity_id=period.entity_id)}
    items = {i.code: i for i in PayItem.objects.filter(entity_id=period.entity_id, is_active=True)}
    errors, ok = [], []
    for n, row in enumerate(rows, start=2):
        if not any(c.strip() for c in row):
            continue
        cells = [c.strip() for c in row] + [""] * 6
        e, item = employees.get(cells[0]), items.get(cells[1].upper())
        if e is None:
            errors.append({"line": n, "error": _("Unknown employee number: %(v)s") % {"v": cells[0]}})
            continue
        if item is None:
            errors.append({"line": n, "error": _("Unknown item: %(v)s") % {"v": cells[1]}})
            continue
        try:
            q, r, a = _dec(cells[2], "quantity"), _dec(cells[3], "rate"), _dec(cells[4], "amount")
        except ValidationError:
            errors.append({"line": n, "error": _("Quantity, rate or amount is not a number.")})
            continue
        if q is None and a is None:
            errors.append({"line": n, "error": _("Enter a quantity or an amount.")})
            continue
        ok.append(VariableElement(entity_id=period.entity_id, period=period, employee=e, item=item, quantity=q,
                                  rate=r, amount=a, note=cells[5][:255], source=VariableElement.Source.IMPORT,
                                  created_by=actor_or_none(actor)))
    if not dry_run and not errors:
        VariableElement.objects.bulk_create(ok)
        audit.log(actor=actor, action="payroll.variables_imported", obj=period, data={"rows": len(ok)})
    return {"dry_run": dry_run or bool(errors), "lines": len(rows), "created": 0 if dry_run or errors else len(ok),
            "valid": len(ok), "errors": errors}


@transaction.atomic
def set_fixed(*, actor, employee: Employee, item: PayItem, valid_from, amount=None, quantity=None, rate=None,
              valid_to=None) -> FixedElement:
    """F06 — recurring element; the previous one of the same item ends the day before."""
    import datetime as dt
    require(actor, perms.PREPARE, employee.entity_id)
    previous = FixedElement.objects.filter(employee=employee, item=item, valid_to__isnull=True,
                                           valid_from__lt=valid_from).first()
    if previous:
        previous.valid_to = valid_from - dt.timedelta(days=1)
        previous.save(update_fields=["valid_to", "updated_at"])
    f = FixedElement.objects.create(entity_id=employee.entity_id, employee=employee, item=item,
                                    amount=_dec(amount, "amount"), quantity=_dec(quantity, "quantity"),
                                    rate=_dec(rate, "rate"), valid_from=valid_from, valid_to=valid_to,
                                    created_by=actor_or_none(actor))
    audit.log(actor=actor, action="payroll.fixed_element", obj=employee, data={"item": item.code})
    return f
