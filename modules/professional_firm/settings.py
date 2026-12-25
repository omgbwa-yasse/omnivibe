"""Configuration checks of module 68."""
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "professional_firm"


@configuration_check(module=M, code="C01", blocking=False, fix="/apps/professional_firm/rates", label=_("Rates"),
                     message=_("Record the hourly rates of the professionals (otherwise the default rate applies)."))
def has_rates(entity_id: int) -> bool:
    from .models import Rate
    return Rate.objects.filter(entity_id=entity_id).exists()
