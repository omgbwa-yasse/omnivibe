"""Configuration check C01 of module 121."""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

NAME = "documents"


@configuration_check(module=NAME, code="C01", blocking=False, label=_("Letterhead and mandatory mentions"),
                     message=_("Enter the entity letterhead and its mandatory mentions (legal form, registration "
                               "numbers)."), fix="/documents")
def letterhead_filled(entity_id: int) -> bool:
    from .models import Letterhead
    return Letterhead.objects.filter(entity_id=entity_id).exclude(footer="").exists()
