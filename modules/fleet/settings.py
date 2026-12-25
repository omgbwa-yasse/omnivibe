"""Parameters P01–P10 and configuration checks C01–C04 (docs/03-configuration.md)."""
from __future__ import annotations

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.sequences import validate_pattern
from omni.core.settings import get_setting, register_usage

NAME = "fleet"
DELIVERY_PATTERN = "numbering.delivery_pattern"
ROUND_PATTERN = "numbering.round_pattern"


def get(entity, key: str):
    return get_setting(NAME, key, entity=entity)


def _flag(value) -> bool:
    return value is True or str(value).lower() in ("true", "1", "yes", "on")


def reminder_days(entity) -> list[int]:
    out = {int(p) for p in (x.strip() for x in str(get(entity, "documents.reminder_days") or "").split(","))
           if p.isdigit() and int(p) <= 365}
    return sorted(out, reverse=True)


def anomaly_percent(entity) -> int:
    return int(get(entity, "fuel.anomaly_percent") or 25)


def max_attempts(entity) -> int:
    return int(get(entity, "deliveries.max_attempts") or 3)


def service_reminder_km(entity) -> int:
    return int(get(entity, "services.reminder_km") or 0)


def service_reminder_days(entity) -> int:
    return int(get(entity, "services.reminder_days") or 0)


def block_expired(entity) -> bool:
    return _flag(get(entity, "rounds.block_expired_documents"))


def tracking_enabled(entity) -> bool:
    return _flag(get(entity, "tracking.enabled"))


def require_signature(entity) -> bool:
    return _flag(get(entity, "deliveries.require_signature"))


def _year_used(model_name: str):
    def used(entity_id: int) -> bool:
        from . import models
        return getattr(models, model_name).objects.filter(entity_id=entity_id,
                                                          created_at__year=timezone.localdate().year).exists()
    return used


register_usage(NAME, DELIVERY_PATTERN, _year_used("Delivery"))
register_usage(NAME, ROUND_PATTERN, _year_used("Round"))


@configuration_check(module=NAME, code="C01", blocking=True, label=_("Numbering formats are valid"),
                     message=_("The numbering formats must contain {SEQ}."), fix="/settings/fleet")
def patterns_valid(entity_id: int) -> bool:
    try:
        for key in (DELIVERY_PATTERN, ROUND_PATTERN):
            validate_pattern(get(entity_id, key))
    except ValueError:
        return False
    return True


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Vehicle types are defined"),
                     message=_("Install the default vehicle types."), fix="/fleet/settings")
def has_types(entity_id: int) -> bool:
    from .models import VehicleType
    return VehicleType.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C03", blocking=False, label=_("A vehicle is available"),
                     message=_("Add your vehicles."), fix="/fleet/vehicles")
def has_vehicle(entity_id: int) -> bool:
    from .models import Vehicle
    return Vehicle.objects.filter(entity_id=entity_id, status=Vehicle.Status.AVAILABLE).exists()


@configuration_check(module=NAME, code="C04", blocking=False, label=_("A driver is active"),
                     message=_("Register your drivers and their licences."), fix="/fleet/vehicles")
def has_driver(entity_id: int) -> bool:
    from .models import Driver
    return Driver.objects.filter(entity_id=entity_id, is_active=True).exists()
