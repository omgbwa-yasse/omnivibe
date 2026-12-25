"""Parameters P01–P10 and configuration checks C01–C04 (docs/03-configuration.md)."""
from __future__ import annotations

from decimal import Decimal

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.models import Entity
from omni.core.sequences import validate_pattern
from omni.core.settings import get_setting, register_usage

NAME = "maintenance"
PATTERNS = {"work_order": "numbering.work_order_pattern", "request": "numbering.request_pattern",
            "equipment": "numbering.equipment_pattern"}
RESETS = {"work_order": "yearly", "request": "yearly", "equipment": "never"}


def get(entity: Entity | int, key: str):
    return get_setting(NAME, key, entity=entity)


def pattern(entity, sequence: str) -> str:
    return get(entity, PATTERNS[sequence])


def hourly_rate(entity) -> Decimal:
    return Decimal(str(get(entity, "labor.hourly_rate") or 0))


def validation_required(entity) -> bool:
    return bool(get(entity, "work_order.validation_required"))


def require_failure_codes(entity) -> bool:
    return bool(get(entity, "work_order.require_failure_codes"))


def lead_days(entity) -> int:
    return int(get(entity, "preventive.lead_days") or 0)


def create_tasks(entity) -> bool:
    return bool(get(entity, "work_order.create_tasks"))


def equipment_optional(entity) -> bool:
    return bool(get(entity, "request.equipment_optional"))


def strictly_increasing(entity) -> bool:
    return bool(get(entity, "meter.strictly_increasing"))


def _used(sequence: str):
    def used(entity_id: int) -> bool:
        from .models import Equipment, MaintenanceRequest, WorkOrder
        year = timezone.localdate().year
        if sequence == "equipment":
            return Equipment.objects.filter(entity_id=entity_id).exists()
        model = WorkOrder if sequence == "work_order" else MaintenanceRequest
        return model.objects.filter(entity_id=entity_id, created_at__year=year).exists()
    return used


for _seq, _key in PATTERNS.items():
    register_usage(NAME, _key, _used(_seq))


@configuration_check(module=NAME, code="C01", blocking=True, label=_("At least one active site"),
                     message=_("Create at least one maintenance site."), fix="/maintenance/sites")
def has_site(entity_id: int) -> bool:
    from .models import Site
    return Site.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("At least one equipment type"),
                     message=_("Create at least one equipment type (or install the defaults)."),
                     fix="/maintenance/settings")
def has_type(entity_id: int) -> bool:
    from .models import EquipmentType
    return EquipmentType.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C03", blocking=True, label=_("Numbering formats are valid"),
                     message=_("The numbering formats must contain {SEQ}."), fix="/settings/maintenance")
def patterns_valid(entity_id: int) -> bool:
    try:
        for key in PATTERNS.values():
            validate_pattern(get(entity_id, key))
    except ValueError:
        return False
    return True


@configuration_check(module=NAME, code="C04", blocking=False, label=_("Failure codes available"),
                     message=_("Failure codes are required at closing but the lists are empty."),
                     fix="/maintenance/settings")
def failure_codes(entity_id: int) -> bool:
    from .models import FailureCause, FailureMode, Remedy
    if not require_failure_codes(entity_id):
        return True
    return all(m.objects.filter(entity_id=entity_id, is_active=True).exists()
               for m in (FailureMode, FailureCause, Remedy))
