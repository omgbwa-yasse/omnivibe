from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "condominium"


@configuration_check(module=M, code="C01", blocking=True, label=_("Every condominium has a general key"),
                     message=_("Create a general allocation key in each condominium."), fix="/m/condominium/keys")
def general_keys(entity_id: int) -> bool:
    from .models import Condominium
    return not Condominium.objects.filter(entity_id=entity_id).exclude(keys__is_general=True).exists()
