from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "church"


@configuration_check(
    module=M,
    code="C01",
    blocking=True,
    label=_("Funds exist"),
    message=_("Create the funds that receive the gifts."),
    fix="/m/church/funds",
)
def has_fund(entity_id: int) -> bool:
    from .models import Fund

    return Fund.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(
    module=M,
    code="C02",
    blocking=True,
    label=_("Service types exist"),
    message=_("Create the types of services."),
    fix="/m/church/service-types",
)
def has_service_type(entity_id: int) -> bool:
    from .models import ServiceType

    return ServiceType.objects.filter(entity_id=entity_id, is_active=True).exists()
