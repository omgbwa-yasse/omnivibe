"""Configuration checks of module 148 (docs/03-configuration.md §3.6)."""
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "public_tenders"


@configuration_check(module=M, code="C01", blocking=True, fix="/apps/public_tenders/rules",
                     label=_("Applicable rules"), message=_("Keep at least one active set of rules."))
def has_rules(entity_id: int) -> bool:
    from .models import RuleSet
    return RuleSet.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=M, code="C02", blocking=True, fix="/apps/public_tenders/criteria",
                     label=_("Decision grid"), message=_("Keep at least one active decision criterion."))
def has_criteria(entity_id: int) -> bool:
    from .models import Criterion
    return Criterion.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=M, code="C03", blocking=False, fix="/apps/public_tenders/rules",
                     label=_("Rules checked"),
                     message=_("Compare the rates and deadlines with the texts in force, then tick « checked »."))
def rules_checked(entity_id: int) -> bool:
    from .models import RuleSet
    return not RuleSet.objects.filter(entity_id=entity_id, is_active=True, checked=False).exists()


@configuration_check(module=M, code="C04", blocking=False, fix="/apps/public_tenders/holidays",
                     label=_("Public holidays"),
                     message=_("Add the movable public holidays of the year: they count in the appeal deadlines."))
def has_movable_holidays(entity_id: int) -> bool:
    from django.utils import timezone

    from .models import PublicHoliday
    return PublicHoliday.objects.filter(entity_id=entity_id, yearly=False,
                                        date__year=timezone.localdate().year).exists()
