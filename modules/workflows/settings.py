"""Configuration checks of module 16 (docs/03-configuration.md §3.6)."""

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "workflows"


@configuration_check(module=M, code="C01", blocking=True, fix="/apps/workflows/definitions",
                     label=_("Circuits"), message=_("Publish at least one circuit."))
def circuits_defined(entity_id: int) -> bool:
    from .models import WorkflowDefinition
    return WorkflowDefinition.objects.filter(entity_id=entity_id, status="published").exists()


@configuration_check(module=M, code="C02", blocking=False, fix="/apps/workflows/calendars",
                     label=_("Working calendar"), message=_("Declare the public holidays of the year."))
def has_holidays(entity_id: int) -> bool:
    from .models import Holiday
    return Holiday.objects.filter(entity_id=entity_id).exists()
