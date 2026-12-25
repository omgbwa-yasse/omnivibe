"""Parameters P01–P02 and configuration checks C01–C02 of module 26."""
from __future__ import annotations

from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.settings import get_setting

NAME = "tax_engine"


def rounding_method(entity_id: int) -> str:
    return str(get_setting(NAME, "rounding.method", entity=entity_id))


def prices_include_tax(entity_id: int) -> bool:
    return bool(get_setting(NAME, "prices_include_tax", entity=entity_id))


@configuration_check(module=NAME, code="C01", blocking=True, label=_("At least one tax in force"),
                     message=_("Install the taxes of the country pack or create a tax with a rate in force."),
                     fix="/taxes")
def has_tax_in_force(entity_id: int) -> bool:
    from .models import TaxRate
    today = timezone.localdate()
    return TaxRate.objects.filter(tax__entity_id=entity_id, tax__archived_at__isnull=True, valid_from__lte=today) \
        .filter(Q(valid_until__isnull=True) | Q(valid_until__gte=today)).exists()


@configuration_check(module=NAME, code="C02", blocking=False, label=_("Accounts set on the taxes"),
                     message=_("Some taxes with a non-zero rate have no account: they cannot be posted."),
                     fix="/taxes")
def taxes_have_accounts(entity_id: int) -> bool:
    from .models import Tax
    return not Tax.objects.filter(entity_id=entity_id, archived_at__isnull=True, rates__value__gt=0) \
        .filter(Q(account_sale="") & Q(account_purchase="")).exists()
