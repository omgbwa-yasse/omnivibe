"""Events of module 31, published on the Omni bus once the transaction commits.

Payloads never carry sensitive values (salary, identity numbers): consumers read them through
the public interface `modules.hr.interface` with their own rights.
"""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.hr")

EMPLOYEE_CREATED = "hr.employee_created"
EMPLOYEE_UPDATED = "hr.employee_updated"
EMPLOYEE_HIRED = "hr.employee_hired"
DEPENDENTS_CHANGED = "hr.dependents_changed"
CONTRACT_SIGNED = "hr.contract_signed"
CONTRACT_ACTIVATED = "hr.contract_activated"
CONTRACT_TERMINATED = "hr.contract_terminated"
CONTRACT_SUSPENDED = "hr.contract_suspended"
CONTRACT_RESUMED = "hr.contract_resumed"
AMENDMENT_APPLIED = "hr.amendment_applied"
PROBATION_CONFIRMED = "hr.probation_confirmed"
PROBATION_RENEWED = "hr.probation_renewed"
MOVEMENT_APPLIED = "hr.movement_applied"
ACTING_STARTED = "hr.acting_started"
ACTING_ENDED = "hr.acting_ended"
EXIT_NOTIFIED = "hr.exit_notified"
EXIT_CONFIRMED = "hr.exit_confirmed"
PAY_GRADE_CHANGED = "hr.pay_grade_changed"
DOCUMENT_EXPIRING = "hr.document_expiring"
ALERT = "hr.alert"


def emit(event: str, **payload) -> None:
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("employee_id", ""))
        bus.publish(event, payload)
    transaction.on_commit(_send)


def employee_payload(employee, actor, **extra) -> dict:
    return {"employee_id": str(employee.id), "entity_id": employee.entity_id, "number": employee.number,
            "status": employee.status, "unit_id": employee.unit_id, "user_id": employee.user_id,
            "actor_id": getattr(actor, "id", None), **extra}


def contract_payload(contract, actor, **extra) -> dict:
    return employee_payload(contract.employee, actor, contract_id=str(contract.id), contract_number=contract.number,
                            contract_status=contract.status, starts_on=str(contract.starts_on),
                            ends_on=str(contract.ends_on) if contract.ends_on else None, **extra)
