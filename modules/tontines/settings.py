"""Configuration checks of module 99."""
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "tontines"


@configuration_check(module=M, code="C01", blocking=False, fix="/apps/tontines/penalty-types", label=_("Fines"),
                     message=_("Define the fines of the internal rules (late, absence)."))
def has_fines(entity_id: int) -> bool:
    from .models import PenaltyType
    return PenaltyType.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=M, code="C02", blocking=False, fix="/apps/tontines/aid-types", label=_("Aid"),
                     message=_("Define the aid of the solidarity fund."))
def has_aid(entity_id: int) -> bool:
    from .models import AidType
    return AidType.objects.filter(entity_id=entity_id, is_active=True).exists()
