"""Configuration checks of the AML pack (parameters are declared in omni_manifest.yaml)."""
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "compliance_aml"


@configuration_check(module=M, code="C01", blocking=True, label=_("A sanctions list is loaded"),
                     message=_("Import at least one sanctions list (UN, national) before executing operations."),
                     fix="/m/compliance_aml/watchlists")
def has_sanctions_list(entity_id: int) -> bool:
    from .models import Watchlist
    return Watchlist.objects.filter(entity_id=entity_id, kind="sanctions", is_active=True,
                                    entries__isnull=False).exists()


@configuration_check(module=M, code="C02", blocking=True, label=_("A compliance officer can decide alerts"),
                     message=_("Grant compliance_aml.report_alert to the AML compliance officer's position."),
                     fix="/settings/positions")
def has_officer(entity_id: int) -> bool:
    from omni.core.models import Grant
    return Grant.objects.filter(permission=f"{M}.report_alert", deny=False,
                                position__unit__entity_id=entity_id).exists()
