"""Parameters P01–P14 and configuration checks C01–C08 of module 32 (docs/03-configuration.md).

When the entity never set a parameter, the value proposed by the payroll pack of its country
(`addons/payroll_<cc>/data.py → SETTINGS`) replaces the module default.
"""
from __future__ import annotations

from decimal import Decimal
from importlib import import_module
from types import ModuleType
from typing import Any

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core import sequences
from omni.core.configuration import configuration_check
from omni.core.models import Entity
from omni.core.packs import pack_code
from omni.core.settings import resolve

NAME = "payroll"


def pack_data(entity: Entity | int) -> ModuleType | None:
    """Data of the payroll pack (mandatory add-on `payroll_<cc>`) of the entity's country."""
    if not isinstance(entity, Entity):
        entity = Entity.objects.get(pk=entity)
    code = pack_code(entity)
    if not code.isalpha():
        return None
    try:
        return import_module(f"addons.payroll_{code}.data")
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


def mapping(entity_id: int) -> dict[str, str]:
    """P06 — source key → item code; the pack proposes it, the entity may override it."""
    value = setting("import.mapping", entity_id)
    if not value:
        data = pack_data(entity_id)
        value = getattr(data, "MAPPING", {}) if data else {}
    return dict(value or {})


@configuration_check(module=NAME, code="C01", blocking=True, label=_("Payroll pack"),
                     message=_("Install the payroll pack of the country (Configuration → Install the pack)."),
                     fix="/payroll/config")
def has_pack(entity_id: int) -> bool:
    from .models import PayItem
    return pack_data(entity_id) is not None and PayItem.objects.filter(entity_id=entity_id, is_system=True).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Pay profile"),
                     message=_("No active pay profile."), fix="/payroll/config")
def has_profile(entity_id: int) -> bool:
    from .models import PayProfile
    return PayProfile.objects.filter(entity_id=entity_id, is_active=True, lines__isnull=False).exists()


@configuration_check(module=NAME, code="C03", blocking=True, label=_("Payslip numbering"),
                     message=_("The number format must contain {SEQ}."), fix="/settings/payroll")
def valid_pattern(entity_id: int) -> bool:
    try:
        sequences.validate_pattern(str(setting("numbering.payslip_pattern", entity_id)))
    except ValueError:
        return False
    return True


@configuration_check(module=NAME, code="C04", blocking=True, label=_("Employer registration"),
                     message=_("Complete the social and tax regime of the entity."), fix="/payroll/config")
def has_registration(entity_id: int) -> bool:
    from .models import EmployerRegistration
    r = EmployerRegistration.objects.filter(entity_id=entity_id).first()
    return bool(r and r.social_number and r.tax_id and r.family_regime and r.risk_class)


@configuration_check(module=NAME, code="C05", blocking=True, label=_("Dated values"),
                     message=_("A constant or scale has no value at the date of the open period."),
                     fix="/payroll/config")
def values_valid(entity_id: int) -> bool:
    from .services.references import missing_values
    return not missing_values(entity_id, timezone.localdate())


@configuration_check(module=NAME, code="C06", blocking=False, label=_("Values to verify"),
                     message=_("Some values of the pack still have to be confirmed."), fix="/payroll/config")
def nothing_to_verify(entity_id: int) -> bool:
    from .services.references import to_verify
    return not to_verify(entity_id)


@configuration_check(module=NAME, code="C07", blocking=False, label=_("Time and shift mapping"),
                     message=_("A mapping points to an unknown item."), fix="/settings/payroll")
def mapping_valid(entity_id: int) -> bool:
    from .models import PayItem
    codes = set(PayItem.objects.filter(entity_id=entity_id).values_list("code", flat=True))
    return all(v in codes for v in mapping(entity_id).values())


@configuration_check(module=NAME, code="C08", blocking=False, label=_("Payslip layout reviewed"),
                     message=_("Check the payslip layout (mandatory mentions)."), fix="/settings/payroll")
def layout_reviewed(entity_id: int) -> bool:
    return as_bool("payslip.reviewed", entity_id)
