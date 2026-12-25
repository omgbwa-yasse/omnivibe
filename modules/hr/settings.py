"""Parameters P01–P30 and configuration checks C01–C06 of module 31 (docs/03-configuration.md).

Specs live in omni_manifest.yaml. When the entity never set a parameter, the value proposed by the
HR data of its country pack (`country_packs/<cc>/hr.py → SETTINGS`) replaces the module default:
the pack never imposes, the client always has the last word.
"""
from __future__ import annotations

from decimal import Decimal
from importlib import import_module
from types import ModuleType
from typing import Any

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.models import Entity
from omni.core.packs import pack_code
from omni.core.settings import register_usage, resolve

NAME = "hr"


def pack_data(entity: Entity | int) -> ModuleType | None:
    """HR data of the entity's country pack, or None."""
    if not isinstance(entity, Entity):
        entity = Entity.objects.get(pk=entity)
    code = pack_code(entity)
    if not code.isalpha():
        return None
    try:
        return import_module(f"country_packs.{code}.hr")
    except ModuleNotFoundError:
        return None


def setting(key: str, entity_id: int, user=None) -> Any:
    r = resolve(NAME, key, entity=entity_id, user=user)
    if r.source == "default":
        data = pack_data(entity_id)
        proposed = getattr(data, "SETTINGS", {}) if data else {}
        if key in proposed:
            return proposed[key]
    return r.value


def as_int(key: str, entity_id: int) -> int:
    return int(setting(key, entity_id))


def as_bool(key: str, entity_id: int) -> bool:
    return bool(setting(key, entity_id))


def as_decimal(key: str, entity_id: int) -> Decimal:
    return Decimal(str(setting(key, entity_id)))


def allowed_extensions(entity_id: int) -> set[str]:
    raw = str(setting("documents.allowed_extensions", entity_id) or "")
    return {e.strip().lower().lstrip(".") for e in raw.split(",") if e.strip()}


def age_bands(entity_id: int) -> list[int]:
    out = []
    for part in str(setting("reports.age_bands", entity_id) or "").split(","):
        if part.strip().isdigit():
            out.append(int(part))
    return sorted(set(out))


# ── Usage locks: a numbering format no longer changes once it produced numbers ───────────────
def _employees_exist(entity_id: int) -> bool:
    from .models import Employee
    return Employee.objects.filter(entity_id=entity_id).exists()


def _contracts_exist(entity_id: int) -> bool:
    from .models import Contract
    return Contract.objects.filter(entity_id=entity_id).exists()


register_usage(NAME, "numbering.employee_pattern", _employees_exist)
register_usage(NAME, "numbering.contract_pattern", _contracts_exist)


# ── Configuration checks (docs/03 §3.6) ───────────────────────────────────────────────────────
@configuration_check(module=NAME, code="C01", blocking=True, label=_("Employee types"),
                     message=_("Create at least one active employee type."), fix="/settings/hr/employee-types")
def has_employee_type(entity_id: int) -> bool:
    from .models import EmployeeType
    return EmployeeType.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Contract types"),
                     message=_("Create at least one active contract type."), fix="/settings/hr/contract-types")
def has_contract_type(entity_id: int) -> bool:
    from .models import ContractType
    return ContractType.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C03", blocking=True, label=_("Jobs"),
                     message=_("Create at least one job."), fix="/settings/hr/jobs")
def has_job(entity_id: int) -> bool:
    from .models import Job
    return Job.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C04", blocking=True, label=_("Exit reasons"),
                     message=_("Create the exit reasons (delivered by the country pack)."),
                     fix="/settings/hr/exit-reasons")
def has_exit_reason(entity_id: int) -> bool:
    from .models import ExitReason
    return ExitReason.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C05", blocking=False, label=_("Collective agreement and pay grades"),
                     message=_("Enter the pay grades to check salaries against the minimum."),
                     fix="/settings/hr/pay-grades")
def has_pay_grades(entity_id: int) -> bool:
    from .models import PayGrade
    return PayGrade.objects.filter(entity_id=entity_id).exists()


@configuration_check(module=NAME, code="C06", blocking=False, label=_("HR country data"),
                     message=_("No HR data for the entity's country: legal values are module defaults."),
                     fix="/settings/hr")
def has_pack(entity_id: int) -> bool:
    return pack_data(entity_id) is not None
