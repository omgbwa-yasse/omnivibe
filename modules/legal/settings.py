"""Parameters P01–P07 and configuration checks C01–C04 (docs/03-configuration.md)."""
from __future__ import annotations

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.sequences import validate_pattern
from omni.core.settings import get_setting, register_usage

NAME = "legal"
PATTERN = "numbering.matter_pattern"


def get(entity, key: str):
    return get_setting(NAME, key, entity=entity)


def pattern(entity) -> str:
    return get(entity, PATTERN)


def advice_type_code(entity) -> str:
    return str(get(entity, "advice.type_code") or "advice")


def deadline_reminder_days(entity) -> list[int]:
    out = set()
    for part in str(get(entity, "deadlines.reminder_days") or "").split(","):
        part = part.strip()
        if part.isdigit() and int(part) <= 90:
            out.add(int(part))
    return sorted(out, reverse=True)


def drop_open_deadlines(entity) -> bool:
    return bool(get(entity, "closing.drop_open_deadlines"))


def hearing_reminder_days(entity) -> int:
    return int(get(entity, "hearings.reminder_days") or 0)


def provision_required(entity) -> bool:
    return bool(get(entity, "risk.provision_required"))


def review_days(entity) -> int:
    return int(get(entity, "review.default_days") or 0)


def _used(entity_id: int) -> bool:
    from .models import Matter
    return Matter.objects.filter(entity_id=entity_id, created_at__year=timezone.localdate().year).exists()


register_usage(NAME, PATTERN, _used)


@configuration_check(module=NAME, code="C01", blocking=True, label=_("At least one matter type"),
                     message=_("Create a matter type (or install the defaults)."), fix="/legal")
def has_type(entity_id: int) -> bool:
    from .models import MatterType
    return MatterType.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Numbering format is valid"),
                     message=_("The numbering format must contain {SEQ}."), fix="/settings/legal")
def pattern_valid(entity_id: int) -> bool:
    try:
        validate_pattern(pattern(entity_id))
    except ValueError:
        return False
    return True


@configuration_check(module=NAME, code="C03", blocking=False, label=_("Advice requests have a type"),
                     message=_("The type of advice requests must exist and be of nature advice."),
                     fix="/settings/legal")
def advice_type_ok(entity_id: int) -> bool:
    from .models import Kind, MatterType
    return MatterType.objects.filter(entity_id=entity_id, code=advice_type_code(entity_id), kind=Kind.ADVICE,
                                     is_active=True).exists()


@configuration_check(module=NAME, code="C04", blocking=False, label=_("Someone heads the legal team"),
                     message=_("Grant legal.manage to at least one person."), fix="/users")
def has_manager(entity_id: int) -> bool:
    from django.db.models import Q

    from omni.core.models import Grant
    return Grant.objects.filter(permission="legal.manage", deny=False).filter(
        Q(position__unit__entity_id=entity_id) | Q(entity_id=entity_id)).exists()
