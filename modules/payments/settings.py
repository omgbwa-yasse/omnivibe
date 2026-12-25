"""Configuration checks of module 28."""
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "payments"


@configuration_check(module=M, code="C01", blocking=True, label=_("Every active method has a treasury account"),
                     message=_("Link each active payment method to a treasury account."),
                     fix="/m/payments/methods")
def methods_have_account(entity_id: int) -> bool:
    from .models import PaymentMethod
    active = PaymentMethod.objects.filter(entity_id=entity_id, is_active=True)
    return active.exists() and not active.filter(account__isnull=True).exists()
