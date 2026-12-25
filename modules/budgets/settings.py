"""Parameters P01–P03 and configuration check C01 of module 29."""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.settings import get_setting

NAME = "budgets"


def control_mode(entity_id: int) -> str:
    return str(get_setting(NAME, "control.mode", entity=entity_id) or "warn")


def alert_threshold(entity_id: int) -> int:
    return int(get_setting(NAME, "alert.threshold_percent", entity=entity_id) or 80)


def transfer_max_percent(entity_id: int) -> int:
    return int(get_setting(NAME, "transfer.max_percent", entity=entity_id))


@configuration_check(module=NAME, code="C01", blocking=False, label=_("A budget in force"),
                     message=_("Prepare and vote the budget of the current year."), fix="/budgets")
def has_budget(entity_id: int) -> bool:
    from .models import Budget

    return Budget.objects.filter(entity_id=entity_id, status=Budget.Status.VOTED).exists()
