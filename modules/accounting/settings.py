"""Parameters P01–P09 and configuration checks C01–C04 of module 25.

Account parameters left blank take the value of the entity's country pack (omni.core.packs): the module itself
holds no country rule.
"""
from __future__ import annotations

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.packs import finance_data
from omni.core.settings import get_setting, register_usage

NAME = "accounting"
SEQUENCE_PREFIX = "accounting.entries"


def value(entity_id: int, key: str):
    v = get_setting(NAME, key, entity=entity_id)
    if v in ("", None):
        data = finance_data(entity_id)
        v = getattr(data, "SETTINGS", {}).get(NAME, {}).get(key, "") if data else ""
    return v


def require_other_validator(entity_id: int) -> bool:
    return bool(get_setting(NAME, "posting.require_other_validator", entity=entity_id))


def numbering_pattern(entity_id: int) -> str:
    return str(get_setting(NAME, "numbering.pattern", entity=entity_id))


def start_month(entity_id: int) -> int:
    return int(get_setting(NAME, "fiscal_year.start_month", entity=entity_id))


def _used(entity_id: int) -> bool:
    from .models import JournalEntry
    return JournalEntry.objects.filter(entity_id=entity_id).exclude(number="").exists()


register_usage(NAME, "numbering.pattern", _used)


@configuration_check(module=NAME, code="C01", blocking=True, label=_("Chart of accounts installed"),
                     message=_("Install the chart of accounts of the country pack or create the accounts."),
                     fix="/accounting/accounts")
def has_chart(entity_id: int) -> bool:
    from .models import Account
    return Account.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Open fiscal year covering today"),
                     message=_("Open the fiscal year of today's date."), fix="/accounting/settings")
def has_open_year(entity_id: int) -> bool:
    from .models import FiscalYear
    today = timezone.localdate()
    return FiscalYear.objects.filter(entity_id=entity_id, state="open", start__lte=today, end__gte=today).exists()


@configuration_check(module=NAME, code="C03", blocking=True, label=_("Sales, purchases and miscellaneous journals"),
                     message=_("Create at least one active sales, purchases and miscellaneous journal."),
                     fix="/accounting/settings")
def has_journals(entity_id: int) -> bool:
    from .models import Journal
    kinds = set(Journal.objects.filter(entity_id=entity_id, is_active=True).values_list("kind", flat=True))
    return {"sale", "purchase", "general"} <= kinds


@configuration_check(module=NAME, code="C04", blocking=False, label=_("Closing and exchange accounts"),
                     message=_("Set the result and exchange difference accounts (P05–P08)."),
                     fix="/accounting/settings")
def closing_accounts(entity_id: int) -> bool:
    from .models import Account
    codes = [value(entity_id, k) for k in ("closing.result_profit", "closing.result_loss", "fx.gain_account",
                                           "fx.loss_account")]
    return all(codes) and Account.objects.filter(entity_id=entity_id, code__in=codes).count() >= len(set(codes))
