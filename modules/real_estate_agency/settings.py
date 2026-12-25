from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "real_estate_agency"


@configuration_check(module=M, code="C01", blocking=False, label=_("Commission tax rate reviewed"),
                     message=_("Check the tax rate applied to agency commissions."), fix="/settings/real_estate_agency")
def tax_reviewed(entity_id: int) -> bool:
    from omni.core.models import SettingValue
    return SettingValue.objects.filter(module=M, key="commission.tax_rate").exists()
