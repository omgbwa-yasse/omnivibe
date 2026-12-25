"""RG17 — exit confirmed in module 31: future enrolments withdrawn, open needs rejected."""
from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from modules.hr.models import Employee
from omni.core.activation import is_enabled
from omni.events import bus

from ..models import Enrollment, TrainingNeed


def on_exit(event: str, payload: dict) -> None:
    entity_id = payload.get("entity_id")
    if not entity_id or not is_enabled("training", entity_id):
        return
    employee = Employee.objects.filter(pk=payload.get("employee_id")).first()
    if employee is None:
        return
    with transaction.atomic():
        Enrollment.objects.filter(employee=employee, status__in=Enrollment.ACTIVE,
                                  session__status__in=("draft", "open", "confirmed")).update(
            status=Enrollment.Status.WITHDRAWN, withdrawn_reason="exit", withdrawn_at=timezone.now())
        TrainingNeed.objects.filter(employee=employee, status__in=TrainingNeed.OPEN).update(
            status=TrainingNeed.Status.REJECTED, decision_note="exit", decided_at=timezone.now())


def subscribe() -> None:
    bus.subscribe("hr.exit_confirmed", on_exit)
