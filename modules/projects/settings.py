"""Parameters and configuration checks of module 13 (docs/03-configuration.md)."""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.models import Entity
from omni.core.sequences import validate_pattern
from omni.core.settings import get_setting, register_usage

NAME = "projects"
PATTERN_KEY = "numbering.pattern"


def number_pattern(entity: Entity | int) -> str:
    return get_setting(NAME, PATTERN_KEY, entity=entity)


def warn_overrun(entity: Entity | int) -> bool:
    return bool(get_setting(NAME, "budget.warn_overrun", entity=entity))


def _used(entity_id: int) -> bool:
    from .models import Project
    return Project.objects.filter(entity_id=entity_id).exists()


register_usage(NAME, PATTERN_KEY, _used)


@configuration_check(module=NAME, code="C01", blocking=True, label=_("Numbering format is valid"),
                     message=_("The project code format must contain {SEQ}."), fix="/settings/projects")
def pattern_valid(entity_id: int) -> bool:
    try:
        validate_pattern(get_setting(NAME, PATTERN_KEY, entity=entity_id))
    except ValueError:
        return False
    return True
