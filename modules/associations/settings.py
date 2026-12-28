from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "associations"


@configuration_check(module=M, code="C01", blocking=True, label=_("Member categories exist"),
                     message=_("Create the member categories."), fix="/m/associations/categories")
def has_category(entity_id: int) -> bool:
    from .models import MemberCategory

    return MemberCategory.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=M, code="C02", blocking=False, label=_("Dues scales exist"),
                     message=_("Set the dues scales of each association."), fix="/m/associations/scales")
def has_scale(entity_id: int) -> bool:
    from .models import DuesScale

    return DuesScale.objects.filter(entity_id=entity_id).exists()
