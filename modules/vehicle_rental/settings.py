"""Configuration checks of module 63 (docs/03-configuration.md §3.6)."""

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "vehicle_rental"


@configuration_check(
    module=M,
    code="C01",
    blocking=True,
    fix="/apps/vehicle_rental?r=categories",
    label=_("Categories and rates"),
    message=_("Create at least one active category with a daily rate."),
)
def has_category(entity_id: int) -> bool:
    from .models import Category

    return Category.objects.filter(entity_id=entity_id, is_active=True, daily_rate__gt=0).exists()


@configuration_check(
    module=M,
    code="C02",
    blocking=False,
    fix="/apps/vehicle_rental?r=branches",
    label=_("Branches"),
    message=_("Declare your branches to handle pick-ups, returns and transfers."),
)
def has_branch(entity_id: int) -> bool:
    from .models import Branch

    return Branch.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(
    module=M,
    code="C03",
    blocking=False,
    fix="/apps/vehicle_rental?r=documents",
    label=_("Vehicle insurance"),
    message=_("Some vehicles in service have no valid insurance."),
)
def fleet_insured(entity_id: int) -> bool:
    from .models import FleetVehicle
    from .services import documents_valid

    today = timezone.localdate()
    return all(
        "insurance" not in documents_valid(v, today)
        for v in FleetVehicle.objects.filter(entity_id=entity_id, archived_at__isnull=True).exclude(status="retired")
    )


@configuration_check(
    module=M,
    code="C04",
    blocking=False,
    fix="/apps/vehicle_rental?r=categories",
    label=_("Excess"),
    message=_("Set the excess of each category to cap the damages charged."),
)
def has_excess(entity_id: int) -> bool:
    from .models import Category

    return not Category.objects.filter(entity_id=entity_id, is_active=True, excess=0).exists()
