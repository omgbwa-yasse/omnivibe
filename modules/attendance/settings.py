"""Parameters P01–P28 and configuration checks C01–C05 of module 33 (docs/03-configuration.md).

When the entity never set a parameter, the value proposed by its country pack
(`country_packs/<cc>/attendance.py → SETTINGS`) replaces the module default.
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

NAME = "attendance"


def pack_data(entity: Entity | int) -> ModuleType | None:
    if not isinstance(entity, Entity):
        entity = Entity.objects.get(pk=entity)
    code = pack_code(entity)
    if not code.isalpha():
        return None
    try:
        return import_module(f"country_packs.{code}.attendance")
    except ModuleNotFoundError:
        return None


def setting(key: str, entity_id: int) -> Any:
    r = resolve(NAME, key, entity=entity_id)
    if r.source == "default":
        data = pack_data(entity_id)
        proposed = getattr(data, "SETTINGS", {}) if data else {}
        if key in proposed:
            return proposed[key]
    return r.value


def as_int(key: str, entity_id: int) -> int:
    return int(setting(key, entity_id) or 0)


def as_bool(key: str, entity_id: int) -> bool:
    return bool(setting(key, entity_id))


def as_decimal(key: str, entity_id: int) -> Decimal:
    return Decimal(str(setting(key, entity_id) or 0))


def _requests_exist(entity_id: int) -> bool:
    from .models import LeaveRequest
    return LeaveRequest.objects.filter(entity_id=entity_id).exists()


register_usage(NAME, "numbering.request_pattern", _requests_exist)


@configuration_check(module=NAME, code="C01", blocking=True, label=_("Default schedule"),
                     message=_("Mark one active schedule as the default schedule of the entity."),
                     fix="/attendance/config?list=schedules")
def has_default_schedule(entity_id: int) -> bool:
    from .models import WorkSchedule
    return WorkSchedule.objects.filter(entity_id=entity_id, is_active=True, is_default=True).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Absence types"),
                     message=_("Create at least one active absence type."), fix="/attendance/config?list=types")
def has_absence_type(entity_id: int) -> bool:
    from .models import AbsenceType
    return AbsenceType.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C03", blocking=False, label=_("Public holidays of the year"),
                     message=_("Enter the public holidays of the current year."),
                     fix="/attendance/config?list=holidays")
def has_holidays(entity_id: int) -> bool:
    from django.utils import timezone

    from .models import Holiday
    return Holiday.objects.filter(entity_id=entity_id, date__year=timezone.localdate().year).exists()


@configuration_check(module=NAME, code="C04", blocking=False, label=_("Accrual rules"),
                     message=_("Balance types without accrual rule earn nothing."),
                     fix="/attendance/config?list=accrual")
def balance_types_have_rules(entity_id: int) -> bool:
    from .models import AbsenceType
    return not AbsenceType.objects.filter(entity_id=entity_id, is_active=True, deducts_balance=True,
                                          accrual_rules__isnull=True).exclude(unit="hour").exists()


@configuration_check(module=NAME, code="C05", blocking=False, label=_("Attendance country data"),
                     message=_("No attendance data for the entity's country: legal values are module defaults."),
                     fix="/settings/attendance")
def has_pack(entity_id: int) -> bool:
    return pack_data(entity_id) is not None
