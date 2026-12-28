"""Configuration checks of module 143 (docs/03-configuration.md §3.6)."""

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "forms"


@configuration_check(
    module=M,
    code="C01",
    blocking=False,
    fix="/apps/forms/forms",
    label=_("Published form"),
    message=_("Publish at least one form."),
)
def has_published(entity_id: int) -> bool:
    from .models import Form

    return Form.objects.filter(entity_id=entity_id, status="published").exists()


@configuration_check(
    module=M,
    code="C02",
    blocking=False,
    fix="/settings",
    label=_("Retention period"),
    message=_("Set how long answers are kept (personal data)."),
)
def has_retention(entity_id: int) -> bool:
    from omni.core.settings import get_setting

    return int(get_setting(M, "retention.default_days", entity=entity_id) or 0) > 0
