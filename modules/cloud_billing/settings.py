"""Configuration checks of module 124 (operator level, shown for every entity)."""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

NAME = "cloud_billing"


@configuration_check(module=NAME, code="C01", blocking=True, label=_("At least one active payment provider"),
                     message=_("Configure and activate a payment provider (Stripe, Flutterwave, CinetPay, PayPal, "
                               "transfer)."), fix="/billing/admin")
def has_gateway(entity_id: int) -> bool:
    from .models import GatewayAccount
    return GatewayAccount.objects.filter(is_active=True).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Offers have prices"),
                     message=_("Each active offer not on quote needs at least one price."), fix="/billing/admin")
def plans_priced(entity_id: int) -> bool:
    from .models import Plan, Price
    return all(Price.objects.filter(plan=p, is_active=True).exists()
               for p in Plan.objects.filter(is_active=True, on_quote=False))
