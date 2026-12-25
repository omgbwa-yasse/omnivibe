"""Configuration checks of module 92 (docs/03-configuration.md §3.6)."""

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "warehousing"


@configuration_check(
    module=M,
    code="C01",
    blocking=True,
    fix="/apps/warehousing?r=locations",
    label=_("Locations"),
    message=_("Create at least one open storage location."),
)
def has_location(entity_id: int) -> bool:
    from .models import Location

    return Location.objects.filter(entity_id=entity_id, blocked=False).exclude(kind="dock").exists()


@configuration_check(
    module=M,
    code="C02",
    blocking=False,
    fix="/apps/warehousing?r=locations",
    label=_("Receiving dock"),
    message=_("Create a dock location for guided put-away."),
)
def has_dock(entity_id: int) -> bool:
    from .models import Location

    return Location.objects.filter(entity_id=entity_id, kind="dock").exists()


@configuration_check(
    module=M,
    code="C03",
    blocking=False,
    fix="/apps/warehousing?r=settings",
    label=_("GS1 company prefix"),
    message=_("Enter your GS1 company prefix to print SSCC labels."),
)
def has_gs1(entity_id: int) -> bool:
    from omni.core.settings import get_setting

    return str(get_setting(M, "gs1.company_prefix", entity=entity_id) or "").isdigit()
