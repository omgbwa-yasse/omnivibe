"""F04 — computing widgets under the reader's rights (RG01), colour (RG04), isolation of errors (RG06)."""
from __future__ import annotations

import datetime as dt
import logging
from decimal import Decimal

from django.utils import timezone

from omni import indicators

from ..models import Snapshot, Widget

logger = logging.getLogger("omni.dashboards")


def _dec(v) -> Decimal | None:
    return None if v is None else Decimal(str(v))


def tone(value, *, direction: str, target=None, warn_at=None, alert_at=None) -> str:
    """RG04 — danger beyond alert_at, warning beyond warn_at, success when the target is reached."""
    if value is None:
        return "neutral"
    worse = (lambda a, b: a <= b) if direction == "up" else (lambda a, b: a >= b)
    if alert_at is not None and worse(value, alert_at):
        return "danger"
    if warn_at is not None and worse(value, warn_at):
        return "warning"
    if target is not None:
        reached = value >= target if direction == "up" else value <= target
        return "success" if reached else "neutral"
    return "neutral"


def previous_bounds(start: dt.date, end: dt.date) -> tuple[dt.date, dt.date]:
    days = (end - start).days + 1
    return start - dt.timedelta(days=days), start - dt.timedelta(days=1)


def previous_value(ind, entity_id: int, start: dt.date, end: dt.date) -> Decimal | None:
    """Stock: snapshot of the day before the period; flow: the same indicator over the previous period."""
    if ind.stock:
        return Snapshot.objects.filter(entity_id=entity_id, indicator=ind.code, day__lt=start) \
            .order_by("-day").values_list("value", flat=True).first()
    p_start, p_end = previous_bounds(start, end)
    return _dec(ind.compute(entity_id=entity_id, start=p_start, end=p_end).value)


def history(entity_id: int, code: str, start: dt.date, end: dt.date) -> list[tuple[str, Decimal | None]]:
    """F07 — daily snapshots, for the line of an indicator that has no series of its own."""
    return [(d.isoformat(), v) for d, v in Snapshot.objects.filter(entity_id=entity_id, indicator=code,
                                                                   day__gte=start, day__lte=end)
            .order_by("day").values_list("day", "value")]


def render_widget(w: Widget, user, today: dt.date | None = None) -> dict:
    today = today or timezone.localdate()
    out = {"id": str(w.id), "indicator": w.indicator, "title": w.title, "shape": w.shape, "period": w.period,
           "width": w.width, "order": w.order, "target": w.target, "warn_at": w.warn_at, "alert_at": w.alert_at,
           "status": "ok", "label": w.title, "unit": None, "direction": None, "value": None, "previous": None,
           "series": [], "rows": [], "tone": "neutral"}
    try:
        ind = indicators.get(w.indicator)
    except indicators.UnknownIndicator:
        return {**out, "status": "unknown"}          # module uninstalled
    out.update(label=w.title or str(ind.label), unit=ind.unit, direction=ind.direction)
    if not indicators.can_see(user, ind, w.entity_id):
        return {**out, "status": "restricted"}       # RG01
    start, end = indicators.period_bounds(w.period, today)
    try:
        val = ind.compute(entity_id=w.entity_id, start=start, end=end)
        out["value"] = _dec(val.value)
        out["series"] = [(lbl, _dec(v)) for lbl, v in val.series]
        out["rows"] = val.rows
        if w.shape == "trend":
            out["previous"] = previous_value(ind, w.entity_id, start, end)
        if w.shape == "line" and not out["series"]:
            out["series"] = history(w.entity_id, w.indicator, start, end)
    except Exception:  # noqa: BLE001 — RG06: one failing module never breaks the dashboard
        logger.exception("indicator %s failed", w.indicator)
        return {**out, "status": "error", "value": None, "series": [], "rows": []}
    out["tone"] = tone(out["value"], direction=ind.direction, target=w.target, warn_at=w.warn_at,
                       alert_at=w.alert_at)
    return out


def render_dashboard(dashboard, user, today: dt.date | None = None) -> list[dict]:
    return [render_widget(w, user, today) for w in dashboard.widgets.all()]
