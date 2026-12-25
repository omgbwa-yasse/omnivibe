"""Parameters P01–P13 and configuration checks C01–C04 of module 10 (docs/03-configuration.md).

Specs live in omni_manifest.yaml; this file reads them through the core engine.
"""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings as django_settings
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.settings import get_setting

NAME = "calendar"


def setting(key: str, entity_id: int, user=None):
    return get_setting(NAME, key, entity=entity_id, user=user)


def timezone_name(entity_id: int) -> str:
    """P11; blank means the server time zone."""
    return str(setting("timezone", entity_id) or _core_timezone(entity_id) or django_settings.TIME_ZONE)


def _core_timezone(entity_id: int) -> str:
    """P11 blank: the time zone of module 4 (Localisation), read through the core settings engine."""
    try:
        return str(get_setting("localization", "timezone", entity=entity_id) or "")
    except LookupError:            # module 4 not loaded
        return ""


def tz(entity_id: int) -> ZoneInfo:
    try:
        return ZoneInfo(timezone_name(entity_id))
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo(django_settings.TIME_ZONE)


def workday(entity_id: int) -> tuple[dt.time, dt.time]:
    return (dt.time.fromisoformat(setting("display.workday_start", entity_id)),
            dt.time.fromisoformat(setting("display.workday_end", entity_id)))


def default_reminders(entity_id: int, user=None) -> list[int]:
    return sorted({int(m) for m in setting("reminders.default", entity_id, user) or []})[:5]


@configuration_check(module=NAME, code="C01", blocking=True, label=_("Valid time zone"),
                     message=_("Choose the time zone of the entity."), fix="/settings/calendar")
def timezone_valid(entity_id: int) -> bool:
    try:
        ZoneInfo(timezone_name(entity_id))
    except (ZoneInfoNotFoundError, ValueError):
        return False
    return True


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Consistent working hours"),
                     message=_("The start of working hours must come before the end."), fix="/settings/calendar")
def workday_valid(entity_id: int) -> bool:
    start, end = workday(entity_id)
    return start < end


@configuration_check(module=NAME, code="C03", blocking=True, label=_("At least one active event category"),
                     message=_("Activate at least one event category."), fix="/calendar/calendars")
def has_category(entity_id: int) -> bool:
    from .models import EventCategory
    return EventCategory.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C04", blocking=False, label=_("Entity calendar created"),
                     message=_("Create the entity calendar to share official events."), fix="/calendar/calendars")
def has_entity_calendar(entity_id: int) -> bool:
    from .models import Calendar
    return Calendar.objects.filter(entity_id=entity_id, kind=Calendar.Kind.ENTITY, is_active=True).exists()
