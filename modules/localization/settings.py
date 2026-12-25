"""Configuration checks C01–C02 of module 4."""
from __future__ import annotations

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.settings import get_setting

NAME = "localization"


@configuration_check(module=NAME, code="C01", blocking=False, label=_("Valid time zone"),
                     message=_("Enter an IANA time zone (for example Africa/Douala) or leave it blank."),
                     fix="/settings/localization")
def timezone_valid(entity_id: int) -> bool:
    name = str(get_setting(NAME, "timezone", entity=entity_id) or "")
    if not name:
        return True
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return False
    return True


@configuration_check(module=NAME, code="C02", blocking=False, label=_("Valid format country"),
                     message=_("The format country must be a 2-letter ISO code (for example CM)."),
                     fix="/settings/localization")
def region_valid(entity_id: int) -> bool:
    region = str(get_setting(NAME, "region", entity=entity_id) or "")
    return region == "" or (len(region) == 2 and region.isalpha())
