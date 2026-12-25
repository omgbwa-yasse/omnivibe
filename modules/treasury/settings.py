"""Parameters P01–P04 and configuration checks C01–C02 of module 27."""
from __future__ import annotations

from decimal import Decimal

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.settings import get_setting

NAME = "treasury"


def allow_negative_cash(entity_id: int) -> bool:
    return bool(get_setting(NAME, "cash.allow_negative", entity=entity_id))


def approval_threshold(entity_id: int) -> Decimal:
    return Decimal(str(get_setting(NAME, "transfer.approval_threshold", entity=entity_id) or 0))


def reason_threshold(entity_id: int) -> Decimal:
    return Decimal(str(get_setting(NAME, "cash_count.reason_threshold", entity=entity_id) or 0))


def date_tolerance(entity_id: int) -> int:
    return int(get_setting(NAME, "reconciliation.date_tolerance_days", entity=entity_id))


@configuration_check(module=NAME, code="C01", blocking=True, label=_("At least one treasury account"),
                     message=_("Create a bank account, a cash register or a mobile money wallet."), fix="/treasury")
def has_account(entity_id: int) -> bool:
    from .models import CashAccount
    return CashAccount.objects.filter(entity_id=entity_id, closed_at__isnull=True).exists()


@configuration_check(module=NAME, code="C02", blocking=False, label=_("Movement categories"),
                     message=_("Activate at least one movement category."), fix="/treasury/settings")
def has_categories(entity_id: int) -> bool:
    from .models import MovementCategory
    return MovementCategory.objects.filter(entity_id=entity_id, is_active=True).exists()
