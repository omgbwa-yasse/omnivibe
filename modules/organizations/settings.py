"""Parameter P01 and configuration checks C01–C02 of module 1."""
from __future__ import annotations

from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.models import Assignment, Unit
from omni.core.settings import get_setting

NAME = "organizations"


def max_interim_days(entity_id: int) -> int:
    return int(get_setting(NAME, "assignment.max_interim_days", entity=entity_id))


@configuration_check(module=NAME, code="C01", blocking=True, label=_("At least one active unit"),
                     message=_("Create at least one unit in the organisation chart."), fix="/organization")
def has_unit(entity_id: int) -> bool:
    return Unit.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C02", blocking=False, label=_("At least one position is held"),
                     message=_("Assign at least one person to a position."), fix="/organization")
def has_holder(entity_id: int) -> bool:
    today = timezone.localdate()
    return Assignment.objects.filter(position__unit__entity_id=entity_id, starts_on__lte=today).filter(
        Q(ends_on__isnull=True) | Q(ends_on__gte=today)).exists()
