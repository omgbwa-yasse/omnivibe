"""Configuration checks of module 139."""

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "ai_shell"


@configuration_check(module=M, code="C01", blocking=False, fix="/apps/ai_shell/policies",
                     label=_("AI policies reviewed"),
                     message=_("Review which modules the AI may read or change (sensitive modules: HR, payroll…)."))
def has_policies(entity_id: int) -> bool:
    from .models import ModulePolicy
    return ModulePolicy.objects.filter(entity_id=entity_id).exists()
