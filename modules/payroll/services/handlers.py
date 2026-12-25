"""F15 — reaction to the exits confirmed in module 31: final settlement prepared in the open period."""
from __future__ import annotations

import datetime as dt
import logging
from decimal import Decimal

from django.db import transaction
from django.utils.translation import gettext as _

from modules.hr.models import Employee
from omni.core.activation import is_enabled
from omni.events import bus

from .. import permissions as perms
from ..models import PayItem, VariableElement
from .common import holders, notify
from .period import current_period

logger = logging.getLogger("omni.payroll")


def prepare_final(employee: Employee, exit_on: dt.date) -> int:
    """Paid leave still due (module 33 balance) entered as `ICP` days; notice and severance stay to enter (N06)."""
    period = current_period(employee.entity_id)
    if period is None or not period.starts_on <= exit_on <= period.ends_on:
        return 0
    item = PayItem.objects.filter(entity_id=employee.entity_id, code="ICP", is_active=True).first()
    days = Decimal("0")
    if item and is_enabled("attendance", employee.entity_id):
        from modules.attendance import interface as att
        days = att.leave_days_to_pay(employee, exit_on)
    VariableElement.objects.filter(period=period, employee=employee, note="final.icp").delete()
    if item and days > 0:
        VariableElement.objects.create(entity_id=employee.entity_id, period=period, employee=employee, item=item,
                                       quantity=days, source=VariableElement.Source.ATTENDANCE, note="final.icp")
    return 1


def on_exit(event: str, payload: dict) -> None:
    entity_id = payload.get("entity_id")
    if not entity_id or not is_enabled("payroll", entity_id):
        return
    employee = Employee.objects.filter(pk=payload.get("employee_id")).first()
    if employee is None:
        return
    exit_on = dt.date.fromisoformat(payload["effective_on"]) if payload.get("effective_on") else employee.left_on
    with transaction.atomic():
        prepare_final(employee, exit_on)
    title = _("Exit of %(n)s: final settlement to compute") % {"n": employee.full_name}
    notify("N06", entity_id=entity_id, title=title,
           recipients=holders(entity_id, perms.PREPARE), link="/payroll")


def subscribe() -> None:
    bus.subscribe("hr.exit_confirmed", on_exit)
