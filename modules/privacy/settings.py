"""Parameters P01–P10 and configuration checks C01–C04 (docs/03-configuration.md)."""
from __future__ import annotations

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.sequences import validate_pattern
from omni.core.settings import get_setting, register_usage

NAME = "privacy"
REQUEST_PATTERN = "numbering.request_pattern"
BREACH_PATTERN = "numbering.breach_pattern"
PROCESSING_PATTERN = "numbering.processing_pattern"


def get(entity, key: str):
    return get_setting(NAME, key, entity=entity)


def response_days(entity) -> int:
    return int(get(entity, "requests.response_days") or 30)


def extension_days(entity) -> int:
    return int(get(entity, "requests.extension_days") or 0)


def notify_hours(entity) -> int:
    return int(get(entity, "breaches.notify_hours") or 72)


def review_months(entity) -> int:
    return int(get(entity, "registry.review_months") or 12)


def reminder_days(entity) -> list[int]:
    out = set()
    for part in str(get(entity, "requests.reminder_days") or "").split(","):
        part = part.strip()
        if part.isdigit() and int(part) <= 90:
            out.add(int(part))
    return sorted(out, reverse=True)


def authority(entity) -> str:
    return str(get(entity, "authority.name") or "")


def retention_months(entity) -> int:
    return int(get(entity, "requests.retention_months") or 36)


def _year_used(model_name: str):
    def used(entity_id: int) -> bool:
        from . import models
        return getattr(models, model_name).objects.filter(entity_id=entity_id,
                                                          created_at__year=timezone.localdate().year).exists()
    return used


register_usage(NAME, REQUEST_PATTERN, _year_used("SubjectRequest"))
register_usage(NAME, BREACH_PATTERN, _year_used("Breach"))


@configuration_check(module=NAME, code="C01", blocking=False, label=_("A data protection officer is designated"),
                     message=_("Grant privacy.manage to the data protection officer."), fix="/users")
def has_dpo(entity_id: int) -> bool:
    from django.db.models import Q

    from omni.core.models import Grant
    return Grant.objects.filter(permission="privacy.manage", deny=False).filter(
        Q(position__unit__entity_id=entity_id) | Q(entity_id=entity_id)).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Numbering formats are valid"),
                     message=_("The numbering formats must contain {SEQ}."), fix="/settings/privacy")
def patterns_valid(entity_id: int) -> bool:
    try:
        for key in (REQUEST_PATTERN, BREACH_PATTERN, PROCESSING_PATTERN):
            validate_pattern(get(entity_id, key))
    except ValueError:
        return False
    return True


@configuration_check(module=NAME, code="C03", blocking=True, label=_("Data categories are defined"),
                     message=_("Install the default data categories."), fix="/privacy/settings")
def has_categories(entity_id: int) -> bool:
    from .models import DataCategory
    return DataCategory.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C04", blocking=False, label=_("The record of processing is started"),
                     message=_("Describe and activate your processing activities."), fix="/privacy")
def has_processing(entity_id: int) -> bool:
    from .models import Processing
    return Processing.objects.filter(entity_id=entity_id, status=Processing.Status.ACTIVE).exists()
