"""Configuration checks of module 49 (docs/03-configuration.md §3.6)."""

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "garage"


@configuration_check(
    module=M,
    code="C01",
    blocking=True,
    fix="/apps/garage?r=rates",
    label=_("Labour rates"),
    message=_("Create at least one active labour rate."),
)
def has_rate(entity_id: int) -> bool:
    from .models import LabourRate

    return LabourRate.objects.filter(entity_id=entity_id, is_active=True, hourly_rate__gt=0).exists()


@configuration_check(
    module=M,
    code="C02",
    blocking=False,
    fix="/apps/garage?r=bays",
    label=_("Bays"),
    message=_("Declare the workshop bays to plan the work and measure the load."),
)
def has_bay(entity_id: int) -> bool:
    from .models import Bay

    return Bay.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(
    module=M,
    code="C03",
    blocking=False,
    fix="/apps/garage?r=operations",
    label=_("Flat-rate catalogue"),
    message=_("Fill the flat-rate catalogue: jobs then take their standard time and warranty."),
)
def has_operations(entity_id: int) -> bool:
    from .models import Operation

    return Operation.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(
    module=M,
    code="C04",
    blocking=False,
    fix="/apps/garage?r=inspection-points",
    label=_("Quality control points"),
    message=_("Quality control is required (P09): declare its control points."),
)
def has_qc_points(entity_id: int) -> bool:
    from omni.core.settings import get_setting

    from .models import InspectionPoint

    if not get_setting(M, "qc.required", entity=entity_id):
        return True
    return InspectionPoint.objects.filter(entity_id=entity_id, is_active=True, stage="qc").exists()
