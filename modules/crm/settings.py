"""Configuration checks of module 142 (docs/03-configuration.md §3.6)."""

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "crm"


@configuration_check(module=M, code="C01", blocking=True, fix="/apps/crm?r=pipelines", label=_("Pipeline"),
                     message=_("Create a pipeline with at least one open stage, one won and one lost stage."))
def has_pipeline(entity_id: int) -> bool:
    from .models import Pipeline

    for p in Pipeline.objects.filter(entity_id=entity_id, is_active=True, archived_at__isnull=True):
        kinds = set(p.stages.filter(is_active=True).values_list("kind", flat=True))
        if {"open", "won", "lost"} <= kinds:
            return True
    return False


@configuration_check(module=M, code="C02", blocking=False, fix="/apps/crm?r=teams", label=_("Sales teams"),
                     message=_("Create a sales team with members so leads are assigned automatically."))
def has_team(entity_id: int) -> bool:
    from .models import TeamMember

    return TeamMember.objects.filter(entity_id=entity_id, is_active=True, team__is_active=True).exists()


@configuration_check(module=M, code="C03", blocking=False, fix="/apps/crm?r=lost-reasons", label=_("Lost reasons"),
                     message=_("A lost reason is required (P08): declare the lost reasons."))
def has_lost_reasons(entity_id: int) -> bool:
    from omni.core.settings import get_setting

    from .models import LostReason

    if not get_setting(M, "opportunity.lost_reason_required", entity=entity_id):
        return True
    return LostReason.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=M, code="C04", blocking=False, fix="/apps/crm?r=scoring-rules", label=_("Lead scoring"),
                     message=_("Declare scoring rules so leads are rated hot, warm or cold."))
def has_scoring(entity_id: int) -> bool:
    from .models import ScoringRule

    return ScoringRule.objects.filter(entity_id=entity_id, is_active=True).exists()
