"""Usage locks and configuration checks of module 48 (parameters: omni_manifest.yaml)."""

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.settings import register_usage

M = "property_rental"


def _leases(entity_id: int) -> bool:
    from .models import Lease

    return Lease.objects.filter(entity_id=entity_id).exclude(number="").exists()


def _mandates(entity_id: int) -> bool:
    from .models import ManagementMandate

    return ManagementMandate.objects.filter(entity_id=entity_id).exclude(number="").exists()


register_usage(M, "numbering.lease_pattern", _leases)
register_usage(M, "numbering.mandate_pattern", _mandates)


@configuration_check(
    module=M,
    code="C01",
    blocking=True,
    label=_("At least one property"),
    message=_("Register at least one property."),
    fix="/apps/property_rental/properties",
)
def has_property(entity_id: int) -> bool:
    from .models import Property

    return Property.objects.filter(entity_id=entity_id).exists()


@configuration_check(
    module=M,
    code="C02",
    blocking=False,
    label=_("Reminder levels"),
    message=_("Define at least one reminder level for unpaid rent."),
    fix="/apps/property_rental/reminder-levels",
)
def has_reminder_level(entity_id: int) -> bool:
    from .models import ReminderLevel

    return ReminderLevel.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(
    module=M,
    code="C03",
    blocking=False,
    label=_("Revision index values"),
    message=_("Leases revised by an index need the values of that index."),
    fix="/apps/property_rental/index-values",
)
def index_values_known(entity_id: int) -> bool:
    from .models import IndexValue, Lease

    series = Lease.objects.filter(entity_id=entity_id, index_series__isnull=False).values_list(
        "index_series_id", flat=True
    )
    return all(IndexValue.objects.filter(series_id=s).exists() for s in set(series))
