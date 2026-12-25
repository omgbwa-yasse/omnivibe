"""Configuration checks of module 67."""
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "insurance_brokerage"


@configuration_check(module=M, code="C01", blocking=True, fix="/apps/insurance_brokerage/insurers",
                     label=_("Insurers"), message=_("Register at least one approved insurer."))
def has_insurer(entity_id: int) -> bool:
    from .models import Insurer
    return Insurer.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=M, code="C02", blocking=False, fix="/apps/insurance_brokerage/commission-rates",
                     label=_("Agreements"), message=_("Record the brokerage agreements (commission rates)."))
def has_agreements(entity_id: int) -> bool:
    from .models import CommissionRate
    return CommissionRate.objects.filter(entity_id=entity_id).exists()
