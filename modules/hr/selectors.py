"""Reads of module 31: visibility, delegated scopes (F20, RG33), rights on one record, allowed actions."""
from __future__ import annotations

import datetime as dt

from django.db.models import Q, QuerySet
from django.utils import timezone

from omni.core.activation import exclude_disabled, is_enabled
from omni.core.models import Unit
from omni.core.permissions import filter_queryset, has_perm, permissions_in

from . import permissions as perms
from .models import Contract, ContractSuspension, Employee, HrScope


# ── Delegated scopes ──────────────────────────────────────────────────────────────────────────
def descendants(unit_ids: set[int]) -> set[int]:
    out, frontier = set(unit_ids), set(unit_ids)
    while frontier:
        frontier = set(Unit.objects.filter(parent_id__in=frontier).values_list("id", flat=True)) - out
        out |= frontier
    return out


def delegated_units(user, entity_id: int | None = None) -> set[int]:
    if not user.is_authenticated:
        return set()
    today = timezone.localdate()
    qs = HrScope.objects.filter(user_id=user.pk).filter(
        Q(valid_from__isnull=True) | Q(valid_from__lte=today)).filter(
        Q(valid_until__isnull=True) | Q(valid_until__gte=today))
    if entity_id:
        qs = qs.filter(entity_id=entity_id)
    direct = {u for u, children in qs.values_list("unit_id", "include_children") if not children}
    deep = {u for u, children in qs.values_list("unit_id", "include_children") if children}
    return direct | descendants(deep)


def can(user, permission: str, *, entity_id: int, unit_id: int | None) -> bool:
    """Grant of the position (entity or unit scope) or, for a delegated scope, the permission held anywhere."""
    if has_perm(user, permission, entity_id=entity_id, unit_id=unit_id):
        return True
    if unit_id and unit_id in delegated_units(user, entity_id):
        return permission in permissions_in(user, entity_id, [permission])
    return False


def can_on(user, permission: str, employee: Employee) -> bool:
    return can(user, permission, entity_id=employee.entity_id, unit_id=employee.unit_id)


def scoped(qs: QuerySet, user, permission: str, *, unit_field: str = "unit_id") -> QuerySet:
    """`qs` restricted to `permission`, widened by delegated scopes."""
    base = filter_queryset(qs, user, permission, unit_field=unit_field)
    if not user.is_authenticated or user.is_superuser:
        return base
    extra = Q(pk__in=[])
    for entity_id in {s.entity_id for s in HrScope.objects.filter(user_id=user.pk)}:
        if permission in permissions_in(user, entity_id, [permission]):
            extra |= Q(entity_id=entity_id, **{f"{unit_field}__in": delegated_units(user, entity_id)})
    return qs.filter(Q(pk__in=base.values("pk")) | extra)


def visible_employees(user) -> QuerySet[Employee]:
    """Rights scope + delegated scope + one's own file."""
    qs = Employee.objects.select_related("employee_type", "unit", "job")
    allowed = scoped(qs, user, perms.VIEW)
    if user.is_authenticated:
        allowed = qs.filter(Q(pk__in=allowed.values("pk")) | Q(user_id=user.pk))
    return exclude_disabled(allowed, "hr")


def filter_employees(qs: QuerySet[Employee], params) -> QuerySet[Employee]:
    if entity := params.get("entity"):
        qs = qs.filter(entity_id=entity)
    state = params.get("state", "working")
    if state == "working":
        qs = qs.filter(status__in=[Employee.Status.PROBATION, Employee.Status.ACTIVE, Employee.Status.SUSPENDED])
    elif state == "left":
        qs = qs.filter(status=Employee.Status.LEFT)
    elif state == "draft":
        qs = qs.filter(status=Employee.Status.DRAFT)
    if status := params.get("status"):
        qs = qs.filter(status__in=status.split(","))
    if unit := params.get("unit"):
        qs = qs.filter(unit_id=unit)
    if etype := params.get("employee_type"):
        qs = qs.filter(employee_type_id=etype)
    if job := params.get("job"):
        qs = qs.filter(job_id=job)
    if q := (params.get("q") or "").strip():
        qs = qs.filter(Q(last_name__icontains=q) | Q(first_names__icontains=q) | Q(number__icontains=q)
                       | Q(usage_name__icontains=q) | Q(work_email__icontains=q) | Q(phone__icontains=q))
    if params.get("archived") != "true":
        qs = qs.filter(archived_at__isnull=True)
    allowed = {"last_name", "-last_name", "number", "-number", "hired_on", "-hired_on", "created_at", "-created_at"}
    ordering = [o for o in (params.get("ordering") or "last_name").split(",") if o in allowed]
    return qs.order_by(*(ordering or ["last_name"]), "first_names")


# ── Contract situation at a date ──────────────────────────────────────────────────────────────
def contract_in_force(employee: Employee, on: dt.date | None = None) -> Contract | None:
    on = on or timezone.localdate()
    return (employee.contracts.filter(status__in=[Contract.Status.SIGNED, Contract.Status.ACTIVE], starts_on__lte=on)
            .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=on)).order_by("-starts_on").first())


def conditions_on(contract: Contract, on: dt.date) -> dict:
    """Conditions of the contract in force on `on`: the contract, then every applied amendment up to that date."""
    out = {"base_salary": contract.base_salary, "category": contract.category, "step": contract.step,
           "job_id": contract.job_id, "unit_id": contract.unit_id, "position_id": contract.position_id,
           "weekly_hours": contract.weekly_hours, "ends_on": contract.ends_on}
    for a in contract.amendments.filter(status="applied", effective_on__lte=on).order_by("effective_on", "created_at"):
        for f in ("base_salary", "weekly_hours", "ends_on"):
            if getattr(a, f) is not None:
                out[f] = getattr(a, f)
        for f in ("category", "step"):
            if getattr(a, f):
                out[f] = getattr(a, f)
        for f in ("job_id", "unit_id", "position_id"):
            if getattr(a, f):
                out[f] = getattr(a, f)
    return out


def protected_suspension(contract: Contract, on: dt.date) -> ContractSuspension | None:
    return contract.suspensions.filter(status="active", reason__protected=True, starts_on__lte=on).first()


# ── Allowed actions (same rules as the services, so buttons and API never disagree) ───────────
def employee_actions(user, employee: Employee, cache: dict | None = None) -> list[str]:
    cache = {} if cache is None else cache
    if not is_enabled("hr", employee.entity_id):
        return []

    def perm(p: str) -> bool:
        key = (p, employee.entity_id, employee.unit_id)
        if key not in cache:
            cache[key] = can_on(user, p, employee)
        return cache[key]

    working, left = employee.is_working, employee.status == Employee.Status.LEFT
    rules = {
        "update": not employee.anonymized_at and perm(perms.CHANGE),
        "view_sensitive": perm(perms.VIEW_SENSITIVE) or employee.user_id == getattr(user, "pk", None),
        "add_contract": not left and perm(perms.ADD_CONTRACT),
        "add_movement": working and perm(perms.ADD_MOVEMENT),
        "start_exit": working and perm(perms.MANAGE_EXIT),
        "manage_documents": not employee.anonymized_at and perm(perms.MANAGE_DOCUMENTS),
        "export_personal_data": perm(perms.EXPORT_PERSONAL),
        "delete": employee.status == Employee.Status.DRAFT and not employee.contracts.exists() and perm(perms.CHANGE),
    }
    return [a for a, ok in rules.items() if ok]
