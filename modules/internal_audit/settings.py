"""Parameters P01–P07 and configuration checks C01–C04 (docs/03-configuration.md)."""
from __future__ import annotations

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.sequences import validate_pattern
from omni.core.settings import get_setting, register_usage

NAME = "internal_audit"
PATTERN = "numbering.audit_pattern"


def get(entity, key: str):
    return get_setting(NAME, key, entity=entity)


def pattern(entity) -> str:
    return get(entity, PATTERN)


def block_own_unit(entity) -> bool:
    return bool(get(entity, "independence.block_own_unit"))


def require_responses(entity) -> bool:
    return bool(get(entity, "report.require_responses"))


def reminder_days(entity) -> list[int]:
    out = set()
    for part in str(get(entity, "actions.reminder_days") or "").split(","):
        part = part.strip()
        if part.isdigit() and int(part) <= 90:
            out.add(int(part))
    return sorted(out, reverse=True)


def response_days(entity) -> int:
    return int(get(entity, "response.days") or 15)


def verification_required(entity) -> bool:
    return bool(get(entity, "followup.verification_required"))


def cycle_months(entity) -> int:
    return int(get(entity, "planning.cycle_months") or 36)


def _used(entity_id: int) -> bool:
    from .models import Audit
    return Audit.objects.filter(entity_id=entity_id, created_at__year=timezone.localdate().year).exists()


register_usage(NAME, PATTERN, _used)


@configuration_check(module=NAME, code="C01", blocking=True, label=_("At least one audit type"),
                     message=_("Create an audit type (or install the defaults)."), fix="/internal-audit/settings")
def has_type(entity_id: int) -> bool:
    from .models import AuditType
    return AuditType.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Numbering format is valid"),
                     message=_("The numbering format must contain {SEQ}."), fix="/settings/internal_audit")
def pattern_valid(entity_id: int) -> bool:
    try:
        validate_pattern(pattern(entity_id))
    except ValueError:
        return False
    return True


@configuration_check(module=NAME, code="C03", blocking=False, label=_("Someone heads internal audit"),
                     message=_("Grant internal_audit.manage to at least one person."), fix="/users")
def has_manager(entity_id: int) -> bool:
    from django.db.models import Q

    from omni.core.models import Grant
    return Grant.objects.filter(permission="internal_audit.manage", deny=False).filter(
        Q(position__unit__entity_id=entity_id) | Q(entity_id=entity_id)).exists()


@configuration_check(module=NAME, code="C04", blocking=False, label=_("The audit universe is described"),
                     message=_("Add the auditable areas and rate their risk."), fix="/internal-audit/settings")
def has_area(entity_id: int) -> bool:
    from .models import AuditableArea
    return AuditableArea.objects.filter(entity_id=entity_id, is_active=True).exists()
