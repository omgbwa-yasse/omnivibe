"""GPS trackers of rental vehicles.

RG01 — one tracker per vehicle; it sends its positions with its own token (header X-Tracker-Token, shown once by
       `rotate`); positions older than P05 days (90) are purged every night.
RG02 — alerts, one per episode (a new one only after the vehicle is back to normal):
       over-speed above P01 km/h (120); out of the zone of P02/P03 (centre) and P04 km (0 = no zone);
       moving (> 5 km/h) while no rental agreement covers that moment (native `agreement_at`).
RG03 — an alert names the agreement in progress, so that a fine or an excess can be charged by the branch;
       it raises rental_gps.alert.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import math
import secrets
from decimal import Decimal

from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import RuleError, emit

from .models import Alert, Position, Tracker


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def rotate(t: Tracker, *, actor=None, **_):
    token = "gps_" + secrets.token_urlsafe(24)
    t.token_hash, t.token_hint = digest(token), token[-6:]
    t.save()
    return {"token": token, "message": "Copy this token now: it is not shown again."}


def by_token(token: str) -> Tracker | None:
    return Tracker.objects.filter(token_hash=digest(token or ""), is_active=True).select_related("vehicle").first() \
        if token else None


def _s(entity_id, key, default):
    try:
        v = get_setting("rental_gps", key, entity=entity_id)
        return default if v in (None, "") else v
    except Exception:  # noqa: BLE001
        return default


def km(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(float(lat1)), math.radians(float(lat2))
    dp, dl = p2 - p1, math.radians(float(lon2) - float(lon1))
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def _alert(t: Tracker, kind: str, at, detail: str, agreement) -> None:
    last = Alert.objects.filter(tracker=t).order_by("-at", "-id").first()
    if last is not None and last.kind == kind and not last.handled and (at - last.at) < dt.timedelta(minutes=30):
        return
    a = Alert.objects.create(entity_id=t.entity_id, tracker=t, kind=kind, at=at, detail=detail[:300],
                             agreement_number=getattr(agreement, "number", "") or "")
    emit("rental_gps.alert", a, kind=kind, plate=t.vehicle.plate, agreement=a.agreement_number, title=f"{t.vehicle.plate} : {a.get_kind_display()}")


def ingest(t: Tracker, *, lat, lon, speed=None, at=None) -> Position:
    from modules.vehicle_rental.services import agreement_at
    lat, lon = Decimal(str(lat)), Decimal(str(lon))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise RuleError("RG01", "Invalid coordinates.")
    at = at or timezone.now()
    speed = Decimal(str(speed)) if speed not in (None, "") else None
    p = Position.objects.create(entity_id=t.entity_id, tracker=t, at=at, lat=lat, lon=lon, speed=speed)
    Tracker.objects.filter(pk=t.pk).update(last_at=at, last_lat=lat, last_lon=lon, last_speed=speed)
    agreement = agreement_at(t.vehicle_id, at)
    e = t.entity_id
    if speed is not None and speed > Decimal(str(_s(e, "max_speed", 120))):
        _alert(t, Alert.Kind.SPEED, at, f"{speed} km/h", agreement)
    radius = float(_s(e, "zone_km", 0) or 0)
    if radius:
        d = km(_s(e, "zone_lat", 4.05), _s(e, "zone_lon", 9.7), lat, lon)
        if d > radius:
            _alert(t, Alert.Kind.ZONE, at, f"{d:.0f} km du centre de la zone", agreement)
    if agreement is None and speed is not None and speed > 5:
        _alert(t, Alert.Kind.UNRENTED, at, f"{speed} km/h sans contrat en cours", None)
    return p


def handle(a: Alert, *, actor=None, **_):
    a.handled = True
    a.save(update_fields=["handled"])
    return a


def purge(today=None) -> int:
    now = timezone.now()
    n = 0
    for e in Position.objects.values_list("entity_id", flat=True).distinct():
        days = int(_s(e, "keep_days", 90))
        n += Position.objects.filter(entity_id=e, at__lt=now - dt.timedelta(days=days)).delete()[0]
    return n
