"""Parameters P01–P05 and configuration checks C01–C02 of module 126."""
from __future__ import annotations

from decimal import Decimal

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.settings import get_setting

NAME = "collections"


def _dec(key: str, entity_id: int) -> Decimal:
    try:
        return Decimal(str(get_setting(NAME, key, entity=entity_id) or 0))
    except ArithmeticError:
        return Decimal("0")


def interest_rate(entity_id: int) -> Decimal:
    """P01 — yearly late-payment interest rate (%), shown in the reminders."""
    return _dec("penalty.interest_rate", entity_id)


def fixed_indemnity(entity_id: int) -> Decimal:
    """P02 — fixed recovery indemnity (country pack), shown in the reminders."""
    return _dec("penalty.fixed_indemnity", entity_id)


def promise_grace_days(entity_id: int) -> int:
    return int(get_setting(NAME, "promise.grace_days", entity=entity_id) or 0)


def min_overdue(entity_id: int) -> Decimal:
    return _dec("case.min_overdue", entity_id)


def account_prefix(entity_id: int) -> str:
    return str(get_setting(NAME, "receivables.account_prefix", entity=entity_id) or "")


def auto_email(entity_id: int) -> bool:
    """P06 — the nightly run emails the email-channel reminders itself."""
    return bool(get_setting(NAME, "reminders.auto_email", entity=entity_id))


@configuration_check(module=NAME, code="C01", blocking=True, label=_("A default reminder scenario"),
                     message=_("Keep one active default scenario with at least one step."),
                     fix="/collections/scenarios")
def has_scenario(entity_id: int) -> bool:
    from .models import Scenario

    return Scenario.objects.filter(entity_id=entity_id, is_default=True, is_active=True, steps__isnull=False).exists()


@configuration_check(module=NAME, code="C02", blocking=False, label=_("Customer accounts in the chart"),
                     message=_("The chart of accounts needs receivable accounts (customers)."),
                     fix="/accounting/accounts")
def has_receivable_accounts(entity_id: int) -> bool:
    from modules.accounting.models import Account

    return Account.objects.filter(ledger__entity_id=entity_id, nature="receivable", is_active=True).exists()
