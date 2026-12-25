"""Parameters P01–P08 and configuration checks C01–C04 (docs/03-configuration.md)."""
from __future__ import annotations

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.sequences import validate_pattern
from omni.core.settings import get_setting, register_usage

NAME = "helpdesk"
PATTERNS = {"ticket": "numbering.ticket_pattern", "asset": "numbering.asset_pattern"}
RESETS = {"ticket": "yearly", "asset": "never"}


def get(entity, key: str):
    return get_setting(NAME, key, entity=entity)


def pattern(entity, sequence: str) -> str:
    return get(entity, PATTERNS[sequence])


def auto_close_days(entity) -> int:
    return int(get(entity, "ticket.auto_close_days") or 0)


def reopen_days(entity) -> int:
    return int(get(entity, "ticket.reopen_days") or 0)


def default_resolution_hours(entity) -> int:
    return int(get(entity, "sla.default_resolution_hours") or 72)


def expiry_alert_days(entity) -> int:
    return int(get(entity, "license.expiry_alert_days") or 0)


def create_task(entity) -> bool:
    return bool(get(entity, "ticket.create_task"))


def satisfaction(entity) -> bool:
    return bool(get(entity, "ticket.satisfaction"))


def _used(sequence: str):
    def used(entity_id: int) -> bool:
        from .models import Asset, Ticket
        if sequence == "asset":
            return Asset.objects.filter(entity_id=entity_id).exists()
        return Ticket.objects.filter(entity_id=entity_id, created_at__year=timezone.localdate().year).exists()
    return used


for _seq, _key in PATTERNS.items():
    register_usage(NAME, _key, _used(_seq))


@configuration_check(module=NAME, code="C01", blocking=True, label=_("At least one ticket category"),
                     message=_("Create at least one ticket category (or install the defaults)."),
                     fix="/helpdesk/settings")
def has_category(entity_id: int) -> bool:
    from .models import TicketCategory
    return TicketCategory.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("At least one SLA rule"),
                     message=_("Define the response and resolution delays."), fix="/helpdesk/settings")
def has_sla(entity_id: int) -> bool:
    from .models import SlaRule
    return SlaRule.objects.filter(entity_id=entity_id).exists()


@configuration_check(module=NAME, code="C03", blocking=True, label=_("Numbering formats are valid"),
                     message=_("The numbering formats must contain {SEQ}."), fix="/settings/helpdesk")
def patterns_valid(entity_id: int) -> bool:
    try:
        for key in PATTERNS.values():
            validate_pattern(get(entity_id, key))
    except ValueError:
        return False
    return True


@configuration_check(module=NAME, code="C04", blocking=False, label=_("Every category has a team"),
                     message=_("Some categories have no default team: their tickets wait for manual assignment."),
                     fix="/helpdesk/settings")
def categories_have_team(entity_id: int) -> bool:
    from .models import TicketCategory
    return not TicketCategory.objects.filter(entity_id=entity_id, is_active=True, team__isnull=True).exists()
