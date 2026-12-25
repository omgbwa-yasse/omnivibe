"""Parameters P01–P07 and configuration checks C01–C04 (docs/03-configuration.md)."""
from __future__ import annotations

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.sequences import validate_pattern
from omni.core.settings import get_setting, register_usage

NAME = "quality"
PATTERNS = {"nc": "numbering.nc_pattern", "action": "numbering.action_pattern"}


def get(entity, key: str):
    return get_setting(NAME, key, entity=entity)


def pattern(entity, sequence: str) -> str:
    return get(entity, PATTERNS[sequence])


def analysis_required_from(entity) -> str:
    return str(get(entity, "analysis.required_from") or "major")


def default_days(entity) -> int:
    return int(get(entity, "action.default_days") or 30)


def create_task(entity) -> bool:
    return bool(get(entity, "action.create_task"))


def close_minor_without_action(entity) -> bool:
    return bool(get(entity, "nc.close_minor_without_action"))


def reminder_every_days(entity) -> int:
    return int(get(entity, "action.reminder_every_days") or 7)


def _used(sequence: str):
    def used(entity_id: int) -> bool:
        from .models import Action, NonConformity
        model = NonConformity if sequence == "nc" else Action
        return model.objects.filter(entity_id=entity_id, created_at__year=timezone.localdate().year).exists()
    return used


for _seq, _key in PATTERNS.items():
    register_usage(NAME, _key, _used(_seq))


@configuration_check(module=NAME, code="C01", blocking=True, label=_("At least one non-conformity category"),
                     message=_("Create a non-conformity category (or install the defaults)."), fix="/quality/processes")
def has_category(entity_id: int) -> bool:
    from .models import NcCategory
    return NcCategory.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Numbering formats are valid"),
                     message=_("The numbering formats must contain {SEQ}."), fix="/settings/quality")
def patterns_valid(entity_id: int) -> bool:
    try:
        for key in PATTERNS.values():
            validate_pattern(get(entity_id, key))
    except ValueError:
        return False
    return True


@configuration_check(module=NAME, code="C03", blocking=False, label=_("Processes have an owner"),
                     message=_("Give an owner to each process: he receives its non-conformities."),
                     fix="/quality/processes")
def processes_have_owner(entity_id: int) -> bool:
    from .models import Process
    qs = Process.objects.filter(entity_id=entity_id, is_active=True)
    return qs.exists() and not qs.filter(owner__isnull=True).exists()


@configuration_check(module=NAME, code="C04", blocking=False, label=_("Someone can verify actions"),
                     message=_("Grant quality.verify to at least one person (separation of duties)."), fix="/users")
def has_verifier(entity_id: int) -> bool:
    from omni.core.models import Grant
    return Grant.objects.filter(permission="quality.verify", deny=False).filter(
        position__unit__entity_id=entity_id).exists() or Grant.objects.filter(
        permission="quality.verify", deny=False, entity_id=entity_id).exists()
