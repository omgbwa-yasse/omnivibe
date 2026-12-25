"""Parameters P01–P13 and configuration checks C01–C05 of module 128 (docs/03-configuration.md)."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.utils.translation import gettext_lazy as _

from omni.core import sequences
from omni.core.configuration import configuration_check
from omni.core.settings import resolve

NAME = "ohs"


def setting(key: str, entity_id: int) -> Any:
    return resolve(NAME, key, entity=entity_id).value


def as_int(key: str, entity_id: int) -> int:
    return int(setting(key, entity_id) or 0)


def as_bool(key: str, entity_id: int) -> bool:
    return bool(setting(key, entity_id))


def as_decimal(key: str, entity_id: int) -> Decimal:
    return Decimal(str(setting(key, entity_id) or 0))


@configuration_check(module=NAME, code="C01", blocking=True, label=_("Sites"),
                     message=_("Create at least one active site."), fix="/ohs/config")
def has_site(entity_id: int) -> bool:
    from .models import Site
    return Site.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Numbering"),
                     message=_("The number format must contain {SEQ}."), fix="/ohs/config")
def valid_patterns(entity_id: int) -> bool:
    try:
        for key in ("numbering.incident_pattern", "numbering.permit_pattern", "numbering.inspection_pattern"):
            sequences.validate_pattern(setting(key, entity_id))
    except Exception:  # noqa: BLE001 — any invalid pattern fails the check
        return False
    return True


@configuration_check(module=NAME, code="C03", blocking=True, label=_("HSE manager"),
                     message=_("Give the HSE manager position to someone."), fix="/org")
def has_manager(entity_id: int) -> bool:
    from .permissions import MANAGE
    from .services.common import holders
    return bool(holders(entity_id, MANAGE))


@configuration_check(module=NAME, code="C04", blocking=False, label=_("Risk register"),
                     message=_("Assess the hazards of each site (document unique)."), fix="/ohs/risks")
def sites_assessed(entity_id: int) -> bool:
    from .models import Site
    return not Site.objects.filter(entity_id=entity_id, is_active=True, hazards__isnull=True).exists()


@configuration_check(module=NAME, code="C05", blocking=False, label=_("Declaration delay"),
                     message=_("Confirm the legal delay to declare a work accident in your country."),
                     fix="/ohs/config")
def delay_confirmed(entity_id: int) -> bool:
    return as_bool("declaration.delay_confirmed", entity_id)
