"""Automatic meter readings.

RG01 — a sensor sends its readings with its own token (shown once, kept hashed); an inactive sensor is refused.
RG02 — each reading goes through the maintenance module's own service (record_meter_reading) in the name of the
       sensor's owner: its rules apply (scrapped equipment, increasing values, preventive plans re-evaluated).
RG03 — a value above / below a threshold raises an alert, at most one per sensor and kind until the value comes back
       in range; with `open_request`, a maintenance request is opened through the module's service (detection
       "alarm", urgency high).
"""
from __future__ import annotations

import hashlib
import secrets
from decimal import Decimal

from django.utils import timezone

from omni.sector import RuleError, emit

from .models import Alert, Sensor


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_token(sensor: Sensor) -> str:
    token = "iot_" + secrets.token_urlsafe(24)
    sensor.token_hash, sensor.token_hint = digest(token), token[-6:]
    sensor.save()
    return token


def rotate(sensor: Sensor, *, actor=None, **_):
    return {"token": new_token(sensor), "message": "Copy this token now: it is not shown again."}


def by_token(token: str) -> Sensor | None:
    return Sensor.objects.filter(token_hash=digest(token or ""), is_active=True).select_related(
        "meter__equipment", "owner").first() if token else None


def _open(sensor: Sensor, kind: str) -> bool:
    last = Alert.objects.filter(sensor=sensor).order_by("-id").first()
    return last is not None and last.kind == kind and (sensor.last_value is not None and (
        (kind == "above" and sensor.alert_above is not None and sensor.last_value > sensor.alert_above) or
        (kind == "below" and sensor.alert_below is not None and sensor.last_value < sensor.alert_below)))


def ingest(sensor: Sensor, value, read_at=None):
    from modules.maintenance.services.assets import record_meter_reading
    if not sensor.is_active:
        raise RuleError("RG01", "This sensor is inactive.")
    v = Decimal(str(value))
    kind = "above" if sensor.alert_above is not None and v > sensor.alert_above else \
        "below" if sensor.alert_below is not None and v < sensor.alert_below else ""
    already = bool(kind) and _open(sensor, kind)
    reading = record_meter_reading(actor=sensor.owner, meter=sensor.meter, value=v, read_at=read_at,
                                   note=f"Capteur {sensor.name}")
    sensor.last_seen, sensor.last_value = timezone.now(), v
    sensor.save()
    if kind and not already:
        alert = Alert.objects.create(entity_id=sensor.entity_id, sensor=sensor, value=v, kind=kind)
        if sensor.open_request:
            from modules.maintenance.services.work import create_request
            req = create_request(actor=sensor.owner, entity_id=sensor.entity_id,
                                 equipment_id=sensor.meter.equipment_id, urgency="high", detection="alarm",
                                 description=f"Alerte capteur {sensor.name} : valeur {v} "
                                             f"({'au-dessus de' if kind == 'above' else 'en dessous de'} "
                                             f"{sensor.alert_above if kind == 'above' else sensor.alert_below})")
            alert.request_number = req.number
            alert.save()
        emit("maintenance_iot.alert", alert, kind=kind, value=str(v))
    return reading
