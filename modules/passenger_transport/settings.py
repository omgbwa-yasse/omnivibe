"""Configuration checks of module 64 (docs/03-configuration.md §3.6)."""

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "passenger_transport"


@configuration_check(
    module=M,
    code="C01",
    blocking=True,
    fix="/apps/passenger_transport?r=lines",
    label=_("Lines and fares"),
    message=_("Create a line with its stops and at least one fare."),
)
def has_line(entity_id: int) -> bool:
    from .models import Fare, LineStop

    return (
        LineStop.objects.filter(entity_id=entity_id).exists()
        and Fare.objects.filter(entity_id=entity_id, price__gt=0).exists()
    )


@configuration_check(
    module=M,
    code="C02",
    blocking=True,
    fix="/apps/passenger_transport?r=buses",
    label=_("Buses"),
    message=_("Declare at least one bus in service."),
)
def has_bus(entity_id: int) -> bool:
    from .models import Bus

    return Bus.objects.filter(entity_id=entity_id, status="in_service").exists()


@configuration_check(
    module=M,
    code="C03",
    blocking=False,
    fix="/apps/passenger_transport?r=crew-members",
    label=_("Drivers"),
    message=_("Register your drivers with their licence to assign them."),
)
def has_driver(entity_id: int) -> bool:
    from .models import CrewMember

    return CrewMember.objects.filter(entity_id=entity_id, role="driver", is_active=True).exists()


@configuration_check(
    module=M,
    code="C04",
    blocking=False,
    fix="/apps/passenger_transport?r=bus-documents",
    label=_("Bus documents"),
    message=_("Some buses in service have no valid insurance or inspection."),
)
def buses_documented(entity_id: int) -> bool:
    from .models import Bus
    from .services import documents_missing

    today = timezone.localdate()
    return all(not documents_missing(b, today) for b in Bus.objects.filter(entity_id=entity_id, status="in_service"))
