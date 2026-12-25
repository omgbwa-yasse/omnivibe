"""Module 4 — localisation context of an entity (and of a user inside it).

Everything the interface needs to format dates, numbers and currencies the local way is
reduced to one BCP 47 tag with Unicode extensions, understood by Intl in every browser:

    fr-CM-u-ca-gregory-nu-latn-hc-h23      ar-SA-u-ca-islamic-umalqura-nu-arab-hc-h12

Dates are always stored in the Gregorian calendar and UTC; the calendar and the time zone only
change how they are shown.
"""
from __future__ import annotations

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings as django_settings

from omni.core.models import Entity
from omni.core.settings import get_setting

NAME = "localization"
RTL_LANGUAGES = {"ar", "fa", "he", "ur", "ps", "dv", "yi", "ku"}
WEEKDAY = {"monday": 1, "saturday": 6, "sunday": 7}         # Intl / ISO numbering


def setting(key: str, entity_id: int, user=None):
    return get_setting(NAME, key, entity=entity_id, user=user)


def timezone_name(entity_id: int) -> str:
    name = str(setting("timezone", entity_id) or "") or str(django_settings.TIME_ZONE)
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return str(django_settings.TIME_ZONE)
    return name


def direction(language: str) -> str:
    return "rtl" if language.split("-")[0].lower() in RTL_LANGUAGES else "ltr"


def intl_tag(*, language: str, region: str, calendar: str, numbering: str, hour_cycle: str) -> str:
    base = f"{language}-{region.upper()}" if len(region) == 2 and region.isalpha() else language
    return f"{base}-u-ca-{calendar}-nu-{numbering}-hc-{hour_cycle}"


def context(entity_id: int, user=None) -> dict:
    """A01 — localisation of the entity, with the user's own preferences where allowed."""
    entity = Entity.objects.get(pk=entity_id)
    language = str(setting("language", entity_id, user))
    region = str(setting("region", entity_id) or entity.country or "")
    values = {k: str(setting(k, entity_id, user)) for k in ("calendar", "numbering", "hour_cycle", "week_start")}
    return {
        "language": language,
        "region": region.upper(),
        "direction": direction(language),
        "intl": intl_tag(language=language, region=region, calendar=values["calendar"],
                         numbering=values["numbering"], hour_cycle=values["hour_cycle"]),
        "calendar": values["calendar"],
        "numbering": values["numbering"],
        "hour_cycle": values["hour_cycle"],
        "week_start": values["week_start"],
        "first_day": WEEKDAY[values["week_start"]],
        "timezone": timezone_name(entity_id),
        "measurement": str(setting("measurement", entity_id)),
        "currency": entity.currency,
    }
