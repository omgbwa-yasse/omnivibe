from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "manufacturing"


@configuration_check(
    module=M,
    code="C01",
    blocking=True,
    label=_("Work centres exist"),
    message=_("Create at least one work centre."),
    fix="/m/manufacturing/workcenters",
)
def has_workcenter(entity_id: int) -> bool:
    from .models import Workcenter

    return Workcenter.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(
    module=M,
    code="C02",
    blocking=False,
    label=_("An active bill of materials exists"),
    message=_("Create and activate a bill of materials."),
    fix="/m/manufacturing/boms",
)
def has_bom(entity_id: int) -> bool:
    from .models import Bom

    return Bom.objects.filter(entity_id=entity_id, status="active").exists()
