"""Parameters P01–P12 and configuration checks C01–C03 of module 78 (docs/03-configuration.md).

When the entity never set a parameter, the value proposed by its country pack
(`country_packs/<cc>/shifts.py → SETTINGS`) replaces the module default.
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
from omni.core.settings import resolve

NAME = "shifts"


def pack_data(entity: Entity | int) -> ModuleType | None:
    if not isinstance(entity, Entity):
        entity = Entity.objects.get(pk=entity)
    code = pack_code(entity)
    if not code.isalpha():
        return None
    try:
        return import_module(f"country_packs.{code}.shifts")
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


@configuration_check(module=NAME, code="C01", blocking=True, label=_("Shift types"),
                     message=_("Create at least one active shift type."), fix="/shifts/config")
def has_shift_type(entity_id: int) -> bool:
    from .models import ShiftType
    return ShiftType.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C02", blocking=False, label=_("Work posts and needs"),
                     message=_("Without work posts and needs, coverage cannot be measured."), fix="/shifts/config")
def has_requirements(entity_id: int) -> bool:
    from .models import Requirement
    return Requirement.objects.filter(entity_id=entity_id).exists()


@configuration_check(module=NAME, code="C03", blocking=False, label=_("Shift country data"),
                     message=_("No country data: rest and duration limits are module defaults."),
                     fix="/settings/shifts")
def has_pack(entity_id: int) -> bool:
    return pack_data(entity_id) is not None
