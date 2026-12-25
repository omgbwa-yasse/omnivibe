from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "construction"


@configuration_check(module=M, code="C01", blocking=True, label=_("Work units exist"),
                     message=_("Create the units of measure of works."), fix="/m/construction/work-units")
def has_units(entity_id: int) -> bool:
    from .models import WorkUnit
    return WorkUnit.objects.filter(entity_id=entity_id, is_active=True).exists()
