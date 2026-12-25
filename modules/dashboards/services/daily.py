"""A08–A10 — daily snapshots, threshold alerts (RG07) and purge. Run by `dashboards_daily`."""
from __future__ import annotations

import datetime as dt
import logging
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni import indicators
from omni.core.activation import is_enabled
from omni.core.models import Entity

from .. import events
from .. import settings as conf
from ..models import IndicatorAlert, Snapshot, Widget

logger = logging.getLogger("omni.dashboards")


def _value(code: str, entity_id: int, period: str, today: dt.date) -> Decimal | None:
    v = indicators.compute(code, entity_id=entity_id, period=period, today=today).value
    return None if v is None else Decimal(str(v))


def take_snapshots(entity_id: int, today: dt.date | None = None) -> int:
    """A08 — one value a day per indicator used in a widget or an alert of the entity (P02)."""
    today = today or timezone.localdate()
    if not conf.snapshots_enabled(entity_id):
        return 0
    codes = set(Widget.objects.filter(entity_id=entity_id, dashboard__archived_at__isnull=True)
                .values_list("indicator", flat=True))
    codes |= set(IndicatorAlert.objects.filter(entity_id=entity_id, is_active=True)
                 .values_list("indicator", flat=True))
    n = 0
    for code in sorted(codes):
        try:
            value = _value(code, entity_id, "today", today)
        except indicators.UnknownIndicator:
            continue
        except Exception:  # noqa: BLE001 — RG06
            logger.exception("snapshot of %s failed", code)
            continue
        Snapshot.objects.update_or_create(entity_id=entity_id, indicator=code, day=today, defaults={"value": value})
        n += 1
    return n


def purge(entity_id: int, today: dt.date | None = None) -> int:
    """A10 — P03."""
    today = today or timezone.localdate()
    limit = today - dt.timedelta(days=conf.retention_days(entity_id))
    return Snapshot.objects.filter(entity_id=entity_id, day__lt=limit).delete()[0]


def evaluate_alerts(entity_id: int, today: dt.date | None = None) -> int:
    """A09 — RG07: notify only when the condition goes from false to true; recipients who lost the right to
    the indicator are not told its value (RG01)."""
    today = today or timezone.localdate()
    if not conf.alerts_enabled(entity_id):
        return 0
    fired = 0
    for alert in IndicatorAlert.objects.filter(entity_id=entity_id, is_active=True).prefetch_related("recipients"):
        try:
            ind = indicators.get(alert.indicator)
            value = _value(alert.indicator, entity_id, alert.period, today)
        except indicators.UnknownIndicator:
            continue
        except Exception:  # noqa: BLE001
            logger.exception("alert %s failed", alert.pk)
            continue
        holds = alert.holds(value)
        with transaction.atomic():
            fire = holds and not alert.triggered
            alert.triggered, alert.last_value, alert.last_checked_at = holds, value, timezone.now()
            if fire:
                alert.last_triggered_at = alert.last_checked_at
            alert.save(update_fields=["triggered", "last_value", "last_checked_at", "last_triggered_at",
                                      "updated_at"])
            if fire:
                ids = [u.pk for u in alert.recipients.all() if indicators.can_see(u, ind, entity_id)]
                if ids:
                    events.emit(events.ALERT_TRIGGERED, id=str(alert.id), entity_id=entity_id,
                                indicator=alert.indicator, value=str(value), recipient_ids=ids,
                                title=_("Alert: %(label)s %(op)s %(threshold)s (now %(value)s)") % {
                                    "label": ind.label, "op": alert.get_operator_display(),
                                    "threshold": alert.threshold.normalize(), "value": value.normalize()},
                                link="/dashboards/alerts")
                    fired += 1
    return fired


def run(today: dt.date | None = None) -> dict:
    out = {"snapshots": 0, "alerts": 0, "purged": 0}
    for entity_id in Entity.objects.values_list("pk", flat=True):
        if not is_enabled("dashboards", entity_id):
            continue
        out["snapshots"] += take_snapshots(entity_id, today)
        out["alerts"] += evaluate_alerts(entity_id, today)
        out["purged"] += purge(entity_id, today)
    from .reports import send_scheduled
    out["reports"] = send_scheduled(today)
    return out
