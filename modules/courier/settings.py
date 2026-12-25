"""Configuration checks of module 93 (docs/03-configuration.md §3.6)."""

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "courier"


@configuration_check(
    module=M,
    code="C01",
    blocking=True,
    fix="/apps/courier?r=couriers",
    label=_("Couriers"),
    message=_("Register at least one courier."),
)
def has_courier(entity_id: int) -> bool:
    from .models import Courier

    return Courier.objects.filter(entity_id=entity_id).exists()


@configuration_check(
    module=M,
    code="C02",
    blocking=True,
    fix="/apps/courier?r=service-levels",
    label=_("Service levels"),
    message=_("Keep at least one active service level."),
)
def has_level(entity_id: int) -> bool:
    from .models import ServiceLevel

    return ServiceLevel.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(
    module=M,
    code="C03",
    blocking=False,
    fix="/apps/courier?r=zones",
    label=_("Zones"),
    message=_("Draw your delivery zones to price zone to zone."),
)
def has_zone(entity_id: int) -> bool:
    from .models import Zone

    return Zone.objects.filter(entity_id=entity_id, is_active=True, lat__isnull=False).exists()
