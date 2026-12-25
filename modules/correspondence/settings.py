"""Parameters and configuration checks of module 116 (docs/03-configuration.md).

Specs are declared in omni_manifest.yaml (`settings:`); this file only reads them through the
core engine and registers what the engine cannot know: usage locks and checks C01–C02.
"""
from __future__ import annotations

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.models import Entity, Unit
from omni.core.sequences import validate_pattern
from omni.core.settings import get_setting, register_usage

NAME = "correspondence"
PATTERN_KEYS = {"in": "numbering.incoming_pattern", "out": "numbering.outgoing_pattern"}


def number_pattern(entity: Entity | int, direction: str) -> str:
    return get_setting(NAME, PATTERN_KEYS[direction], entity=entity)


def sequence_name(direction: str) -> str:
    return f"{NAME}.{'incoming' if direction == 'in' else 'outgoing'}"


def deadline_days(entity: Entity | int) -> int:
    return int(get_setting(NAME, "deadline.default_days", entity=entity) or 0)


def _used_this_year(direction: str):
    def used(entity_id: int) -> bool:
        from .models import Mail
        return Mail.objects.filter(entity_id=entity_id, direction=direction,
                                   date__year=timezone.localdate().year).exists()
    return used


for _direction, _key in PATTERN_KEYS.items():
    register_usage(NAME, _key, _used_this_year(_direction))


@configuration_check(module=NAME, code="C01", blocking=True, label=_("At least one unit can receive mail"),
                     message=_("Create at least one unit to which mail can be assigned."), fix="/entities")
def has_unit(entity_id: int) -> bool:
    return Unit.objects.filter(entity_id=entity_id).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Numbering formats are valid"),
                     message=_("The numbering formats must contain {SEQ}."), fix="/settings/correspondence")
def patterns_valid(entity_id: int) -> bool:
    try:
        for key in PATTERN_KEYS.values():
            validate_pattern(get_setting(NAME, key, entity=entity_id))
    except ValueError:
        return False
    return True
