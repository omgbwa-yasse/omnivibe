"""Configuration checks of module 137 (docs/03-configuration.md §3.6)."""

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "workplaces"


@configuration_check(module=M, code="C01", blocking=False, fix="/apps/workplaces/templates",
                     label=_("Space templates"), message=_("Keep at least one active space template."))
def has_templates(entity_id: int) -> bool:
    from .models import WorkplaceTemplate
    return WorkplaceTemplate.objects.filter(entity_id=entity_id, is_active=True).exists()
