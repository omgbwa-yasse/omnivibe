"""Parameters P01–P06 and configuration checks C01–C04 (docs/03-configuration.md)."""
from __future__ import annotations

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.sequences import validate_pattern
from omni.core.settings import get_setting, register_usage

NAME = "field_service"
PATTERN = "numbering.intervention_pattern"


def get(entity, key: str):
    return get_setting(NAME, key, entity=entity)


def pattern(entity) -> str:
    return get(entity, PATTERN)


def default_minutes(entity) -> int:
    return int(get(entity, "schedule.default_minutes") or 60)


def allow_overlap(entity) -> bool:
    return bool(get(entity, "schedule.allow_overlap"))


def max_distance_m(entity) -> int:
    return int(get(entity, "checkin.max_distance_m") or 0)


def signature_default(entity) -> bool:
    return bool(get(entity, "completion.signature_default"))


def reminders_enabled(entity) -> bool:
    return bool(get(entity, "reminders.enabled"))


def _used(entity_id: int) -> bool:
    from .models import Intervention
    return Intervention.objects.filter(entity_id=entity_id, created_at__year=timezone.localdate().year).exists()


register_usage(NAME, PATTERN, _used)


@configuration_check(module=NAME, code="C01", blocking=True, label=_("At least one intervention type"),
                     message=_("Create an intervention type (or install the defaults)."), fix="/field/settings")
def has_type(entity_id: int) -> bool:
    from .models import ServiceType
    return ServiceType.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Numbering format is valid"),
                     message=_("The numbering format must contain {SEQ}."), fix="/settings/field_service")
def pattern_valid(entity_id: int) -> bool:
    try:
        validate_pattern(pattern(entity_id))
    except ValueError:
        return False
    return True


@configuration_check(module=NAME, code="C03", blocking=True, label=_("At least one active technician"),
                     message=_("Declare the technicians who go on site."), fix="/field/technicians")
def has_technician(entity_id: int) -> bool:
    from .models import Technician
    return Technician.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C04", blocking=False, label=_("Someone dispatches"),
                     message=_("Grant field_service.dispatch to at least one person."), fix="/users")
def has_dispatcher(entity_id: int) -> bool:
    from django.db.models import Q

    from omni.core.models import Grant
    return Grant.objects.filter(permission="field_service.dispatch", deny=False).filter(
        Q(position__unit__entity_id=entity_id) | Q(entity_id=entity_id)).exists()
