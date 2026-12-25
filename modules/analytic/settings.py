"""Parameters P01–P02 and configuration checks C01–C02 of module 119."""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.settings import get_setting

NAME = "analytic"


def only_income_expense(entity_id: int) -> bool:
    return bool(get_setting(NAME, "distribution.only_income_expense", entity=entity_id))


def unmatched_section(entity_id: int) -> str:
    return str(get_setting(NAME, "distribution.unmatched_section", entity=entity_id) or "").strip()


@configuration_check(module=NAME, code="C01", blocking=True, label=_("At least one axis with sections"),
                     message=_("Create an axis and at least one section in it."), fix="/analytic/settings")
def has_sections(entity_id: int) -> bool:
    from .models import Section

    return Section.objects.filter(entity_id=entity_id, is_active=True, axis__is_active=True).exists()


@configuration_check(module=NAME, code="C02", blocking=False, label=_("Distribution rules"),
                     message=_("Add a rule so that posted entries are distributed automatically."),
                     fix="/analytic/settings")
def has_rules(entity_id: int) -> bool:
    from .models import DistributionRule

    return DistributionRule.objects.filter(entity_id=entity_id, is_active=True).exists()
