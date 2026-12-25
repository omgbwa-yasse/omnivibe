"""Public interface of module 31 for the other modules (32 Paie, 33, 34, 78, 80, 128, 129).

The only entry point other modules may import from `modules.hr`. It returns plain data; callers check
their own rights. Sensitive values (salary) are returned only to server-side callers that need them (payroll).
"""
from __future__ import annotations

import datetime as dt

from django.utils import timezone

from .models import Employee
from .selectors import conditions_on, contract_in_force
from .services.employee import children_in_charge


def employee_for_user(user_id: int, entity_id: int) -> Employee | None:
    return Employee.objects.filter(user_id=user_id, entity_id=entity_id).first()


def working_employees(entity_id: int, on: dt.date | None = None):
    on = on or timezone.localdate()
    return Employee.objects.filter(entity_id=entity_id, hired_on__lte=on, status__in=["probation", "active",
                                                                                      "suspended"])


def situation(employee_id, on: dt.date | None = None) -> dict | None:
    """Contract conditions in force on `on` (used by 32 Paie, 33 Présences, 78 Planning)."""
    on = on or timezone.localdate()
    e = Employee.objects.filter(pk=employee_id).select_related("entity").first()
    if e is None:
        return None
    c = contract_in_force(e, on)
    if c is None:
        return {"employee_id": str(e.pk), "in_force": False}
    cond = conditions_on(c, on)
    return {"employee_id": str(e.pk), "in_force": True, "contract_id": str(c.pk), "contract_type": c.contract_type.code,
            "contract_kind": c.contract_type.kind, "starts_on": c.starts_on, "ends_on": cond["ends_on"],
            "category": cond["category"], "step": cond["step"], "base_salary": cond["base_salary"],
            "currency": c.currency, "weekly_hours": cond["weekly_hours"], "unit_id": cond["unit_id"],
            "job_id": cond["job_id"], "suspended": e.status == Employee.Status.SUSPENDED,
            "seniority_from": e.seniority_from, "children_in_charge": children_in_charge(e, on),
            "marital_status": e.marital_status}


# ── Rights and recipients reused by 33 Présences (same delegated scopes as HR, RG33) ──────────
def can_on_employee(user, permission: str, employee: Employee) -> bool:
    """`permission` (of any module) on the employee's unit, widened by HR delegated scopes."""
    from .selectors import can_on
    return can_on(user, permission, employee)


def employees_with(user, permission: str):
    """Employees on which `user` holds `permission` (entity or unit grant, delegated scope), plus their own."""
    from django.db.models import Q

    from .selectors import scoped
    qs = Employee.objects.select_related("unit")
    allowed = scoped(qs, user, permission)
    if user.is_authenticated:
        allowed = qs.filter(Q(pk__in=allowed.values("pk")) | Q(user_id=user.pk))
    return allowed


def line_managers(employee: Employee) -> set[int]:
    from .services.common import managers_of
    return managers_of(employee)


def hr_officers(employee: Employee, permission: str) -> set[int]:
    from .services.common import hr_officers_of
    return hr_officers_of(employee, permission)


def seniority_months(employee: Employee, on: dt.date) -> int:
    start = employee.seniority_from or employee.hired_on
    if not start or start > on:
        return 0
    return (on.year - start.year) * 12 + on.month - start.month - (1 if on.day < start.day else 0)


def suspended_on(employee_id, on: dt.date) -> bool:
    """True if a suspension of the employee's contract covers `on` (33 Présences: day not due)."""
    from django.db.models import Q

    from .models import ContractSuspension
    return ContractSuspension.objects.filter(contract__employee_id=employee_id, starts_on__lte=on).filter(
        Q(ended_on__isnull=True, planned_end__isnull=True) | Q(ended_on__gte=on)
        | Q(ended_on__isnull=True, planned_end__gte=on)).exists()


# ── 34 Recrutement, decision D1 ─────────────────────────────────────────────────────────────
def hire_candidate(*, actor, entity_id: int, person: dict, contract: dict, user_id: int | None = None) -> dict:
    """Create a draft employee and a draft contract from an accepted job offer (34 F15).

    `person`: last_name, first_names, sex, birth_date, nationality, employee_type_id, phone, personal_email.
    `contract`: contract_type (code), starts_on, ends_on, job_id, unit_id, base_salary, currency, weekly_hours,
    probation_end. The caller (module 34) has checked `recruitment.hire`; nothing is activated here.
    """
    from django.core.exceptions import ValidationError
    from django.db import transaction

    from .models import ContractType
    from .services.contract import create_contract
    from .services.employee import create_employee

    with transaction.atomic():
        ctype = ContractType.objects.filter(entity_id=entity_id, code=contract.get("contract_type"),
                                            is_active=True).first()
        if ctype is None:
            raise ValidationError({"contract_type": ["Unknown contract type."]})
        confirm = str(person.get("confirm_not_duplicate") or "")
        data = {k: v for k, v in person.items() if v not in (None, "") and k != "confirm_not_duplicate"}
        if user_id:
            data["user_id"] = user_id
        employee = create_employee(actor=actor, entity_id=entity_id, data=data, system=True,
                                   confirm_not_duplicate=confirm)
        terms = {k: v for k, v in contract.items() if k != "contract_type" and v not in (None, "")}
        c, warnings = create_contract(actor=actor, employee=employee, data={"contract_type": ctype, **terms},
                                      system=True)
    return {"employee_id": str(employee.pk), "employee_number": employee.number, "contract_id": str(c.pk),
            "contract_number": c.number, "warnings": warnings}
