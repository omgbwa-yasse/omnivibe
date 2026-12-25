"""Parameters P01–P03 and configuration check C01 of module 5 (docs/03-configuration.md)."""
from __future__ import annotations

from django.conf import settings as django_settings
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.settings import get_setting

NAME = "notifications"


def setting(key: str, entity_id: int, user=None):
    return get_setting(NAME, key, entity=entity_id, user=user)


def email_enabled(entity_id: int, user) -> bool:
    return bool(setting("channels.email", entity_id, user))


def muted(entity_id: int, user) -> set[str]:
    return set(setting("muted", entity_id, user) or [])


def retention_days(entity_id: int) -> int:
    return int(setting("retention_days", entity_id))


def smtp_configured() -> bool:
    backend = getattr(django_settings, "EMAIL_BACKEND", "")
    return "smtp" in backend and bool(getattr(django_settings, "EMAIL_HOST", ""))


@configuration_check(module=NAME, code="C01", blocking=False, label=_("Email server configured"),
                     message=_("Email notifications are enabled but no SMTP server is configured: they are only "
                               "written to the server log."), fix="/settings/notifications")
def email_server(entity_id: int) -> bool:
    return smtp_configured() or not bool(setting("channels.email", entity_id))
