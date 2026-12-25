"""Parameters P01–P05 and configuration checks C01–C02 of module 30."""
from __future__ import annotations

from decimal import Decimal

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.settings import get_setting

NAME = "fixed_assets"


def day_basis(entity_id: int) -> int:
    return 365 if str(get_setting(NAME, "depreciation.day_basis", entity=entity_id)) == "365" else 360


def declining_coefficients(entity_id: int) -> tuple[Decimal, Decimal, Decimal]:
    """Coefficients for 3–4 years, 5–6 years and more than 6 years (P02)."""
    raw = str(get_setting(NAME, "declining.coefficients", entity=entity_id) or "1.5,2,2.5")
    try:
        a, b, c = (Decimal(x.strip()) for x in raw.split(","))
    except (ValueError, ArithmeticError):
        a, b, c = Decimal("1.5"), Decimal("2"), Decimal("2.5")
    return a, b, c


def journal_code(entity_id: int) -> str:
    return str(get_setting(NAME, "journal.code", entity=entity_id) or "OD")


def revaluation_account(entity_id: int) -> str:
    return str(get_setting(NAME, "revaluation.account", entity=entity_id) or "")


def number_prefix(entity_id: int) -> str:
    return str(get_setting(NAME, "numbering.prefix", entity=entity_id) or "IMM")


def _ledger_codes(entity_id: int) -> set[str]:
    from modules.accounting.models import Account

    return set(Account.objects.filter(ledger__entity_id=entity_id, is_active=True).values_list("code", flat=True))


@configuration_check(module=NAME, code="C01", blocking=True, label=_("Asset categories with their accounts"),
                     message=_("Create at least one asset category whose accounts exist in the chart of accounts."),
                     fix="/fixed-assets/categories")
def has_category(entity_id: int) -> bool:
    from .models import Category

    codes = _ledger_codes(entity_id)
    return any({c.asset_account, c.depreciation_account, c.expense_account} <= codes
               for c in Category.objects.filter(entity_id=entity_id, is_active=True))


@configuration_check(module=NAME, code="C02", blocking=False, label=_("Revaluation account"),
                     message=_("Choose an existing account for revaluation differences (P04)."),
                     fix="/settings/modules/fixed_assets")
def has_revaluation_account(entity_id: int) -> bool:
    return revaluation_account(entity_id) in _ledger_codes(entity_id)
