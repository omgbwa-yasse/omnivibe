"""Geofenced punch from a phone.

RG01 — a position less precise than `max_accuracy_m` (default 100 m) is refused (try again outdoors).
RG02 — the punch is accepted when the employee is inside an active zone of his unit (or of the whole entity):
       distance to the centre ≤ radius + accuracy.
RG03 — every attempt is traced, accepted or not; an accepted one creates the attendance punch at server time.
"""
from __future__ import annotations

import math
from decimal import Decimal

from django.db import transaction

from omni.core.settings import get_setting
from omni.sector import RuleError

from .models import Attempt, Zone


def distance_m(lat1, lon1, lat2, lon2) -> float:
    """Haversine distance in metres."""
    r = 6371000.0
    p1, p2 = math.radians(float(lat1)), math.radians(float(lat2))
    dp, dl = p2 - p1, math.radians(float(lon2) - float(lon1))
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _max_accuracy(entity_id: int) -> int:
    try:
        v = get_setting("attendance_geofence", "max_accuracy_m", entity=entity_id)
    except Exception:  # noqa: BLE001
        v = None
    return int(v or 100)


def unit_of(employee):
    from modules.hr.models import Contract
    c = Contract.objects.filter(employee=employee).exclude(status__in=("draft", "cancelled")).order_by("-starts_on") \
        .first()
    return c.unit_id if c else None


def nearest(employee, lat, lon) -> tuple[Zone | None, float]:
    unit = unit_of(employee)
    zones = Zone.objects.filter(entity_id=employee.entity_id, is_active=True)
    zones = [z for z in zones if z.unit_id in (None, unit)]
    best, best_d = None, float("inf")
    for z in zones:
        d = distance_m(lat, lon, z.latitude, z.longitude) - z.radius_m
        if d < best_d:
            best, best_d = z, d
    return best, best_d


@transaction.atomic
def geo_punch(*, actor, employee, latitude, longitude, accuracy_m=0, direction: str = "") -> Attempt:
    from modules.attendance.services.punch import punch
    lat, lon, acc = Decimal(str(latitude)), Decimal(str(longitude)), int(float(accuracy_m or 0))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise RuleError("RG02", "Invalid coordinates.", "latitude")
    zone, beyond = nearest(employee, lat, lon)
    if zone is None:
        raise RuleError("RG02", "No punch zone is defined for your unit.")
    att = Attempt(entity_id=employee.entity_id, employee=employee, latitude=lat.quantize(Decimal("0.000001")),
                  longitude=lon.quantize(Decimal("0.000001")), accuracy_m=acc, zone=zone,
                  distance_m=max(0, int(beyond)))
    if acc > _max_accuracy(employee.entity_id):
        att.result = Attempt.Result.IMPRECISE
    elif beyond > acc:
        att.result = Attempt.Result.OUTSIDE
    else:
        att.result = Attempt.Result.ACCEPTED
        att.punch = punch(actor=actor, employee=employee, direction=direction, note=f"GPS {zone.name}")
    att.save()
    return att
