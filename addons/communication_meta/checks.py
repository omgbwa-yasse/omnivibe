"""Configuration checks of the add-on (docs/03-configuration.md)."""
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "communication_meta"


@configuration_check(module=M, code="C01", blocking=True, fix="/communication/meta",
                     label=_("Connected Meta account"), message=_("Connect a WhatsApp number or a Facebook page."))
def has_account(entity_id: int) -> bool:
    from .models import MetaAccount

    return MetaAccount.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=M, code="C02", blocking=True, fix="/communication/meta",
                     label=_("Connection tested"), message=_("Test the connection of every active account."))
def connection_tested(entity_id: int) -> bool:
    from .models import MetaAccount

    qs = MetaAccount.objects.filter(entity_id=entity_id, is_active=True)
    return qs.exists() and not qs.filter(test_ok=False).exists()


@configuration_check(module=M, code="C03", blocking=False, fix="/communication/meta",
                     label=_("Webhook declared at Meta"),
                     message=_("Declare the webhook address and its verify token in the Meta app."))
def webhook_verified(entity_id: int) -> bool:
    from .models import MetaAccount

    qs = MetaAccount.objects.filter(entity_id=entity_id, is_active=True, provider="meta")
    return not qs.filter(verified_at__isnull=True).exists()
