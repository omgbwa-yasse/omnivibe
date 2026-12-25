"""Parameter P01 and configuration check C01 of module 2."""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.models import Grant
from omni.core.settings import get_setting

NAME = "users"


def password_min_length(entity_id: int) -> int:
    return int(get_setting(NAME, "password.min_length", entity=entity_id))


@configuration_check(module=NAME, code="C01", blocking=False, label=_("Rights given to positions"),
                     message=_("Give rights to at least one position of the entity."), fix="/users/rights")
def has_grants(entity_id: int) -> bool:
    return Grant.objects.filter(position__unit__entity_id=entity_id).exists()
