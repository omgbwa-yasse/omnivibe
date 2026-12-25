"""Parameters P01–P04 and configuration checks C01–C02 (docs/03-configuration.md)."""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _

from omni import indicators
from omni.core.configuration import configuration_check
from omni.core.settings import get_setting

NAME = "dashboards"


def get(entity, key: str):
    return get_setting(NAME, key, entity=entity)


def max_widgets(entity) -> int:
    return int(get(entity, "widgets.max_per_dashboard") or 24)


def snapshots_enabled(entity) -> bool:
    return bool(get(entity, "snapshots.enabled"))


def retention_days(entity) -> int:
    return int(get(entity, "snapshots.retention_days") or 730)


def alerts_enabled(entity) -> bool:
    return bool(get(entity, "alerts.enabled"))


@configuration_check(module=NAME, code="C01", blocking=False, label=_("Indicators are available"),
                     message=_("Install a module that publishes indicators."), fix="/modules")
def has_indicators(entity_id: int) -> bool:
    return bool(indicators.all_indicators())


@configuration_check(module=NAME, code="C02", blocking=False, label=_("A default shared dashboard"),
                     message=_("Mark a shared dashboard as the entity default (or install the defaults)."),
                     fix="/dashboards")
def has_default(entity_id: int) -> bool:
    from .models import Dashboard
    return Dashboard.objects.filter(entity_id=entity_id, is_entity_default=True, archived_at__isnull=True).exists()
