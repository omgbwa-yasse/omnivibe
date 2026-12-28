"""Buses in the fleet.

RG01 — a bus is linked to one fleet vehicle of the same entity with the same plate (spaces and dashes ignored);
       `link_all(entity)` links every bus whose plate is found in the fleet.
RG02 — the mileage follows the fleet: each odometer reading of the vehicle (fleet) updates the bus.
RG03 — a trip is not scheduled on a bus whose fleet vehicle is unavailable or retired, nor whose fleet documents
       (insurance, technical inspection…) have expired on the departure day.
RG04 — `documents(bus)` lists the fleet documents of the bus with their expiry.
"""
from __future__ import annotations

import re

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone

from omni.sector import RuleError

from .models import Link


def _plate(p: str) -> str:
    return re.sub(r"[\s-]", "", p or "").upper()


@receiver(pre_save, sender=Link)
def _check(sender, instance: Link, **_):
    b, v = instance.bus, instance.vehicle
    instance.entity_id = b.entity_id
    if v.entity_id != b.entity_id:
        raise RuleError("RG01", "Choose a fleet vehicle of the entity.", "vehicle")
    if _plate(v.plate) != _plate(b.plate):
        raise RuleError("RG01", "The bus and the fleet vehicle have different plates.", "vehicle")


def link_all(entity_id: int) -> int:
    from modules.fleet.models import Vehicle
    from modules.passenger_transport.models import Bus
    fleet = {_plate(v.plate): v for v in Vehicle.objects.filter(entity_id=entity_id)}
    n = 0
    for b in Bus.objects.filter(entity_id=entity_id):
        v = fleet.get(_plate(b.plate))
        if v and not Link.objects.filter(bus=b).exists() and not Link.objects.filter(vehicle=v).exists():
            Link.objects.create(entity_id=entity_id, bus=b, vehicle=v)
            n += 1
    return n


@receiver(post_save, sender="omni_fleet.OdometerReading")
def _odometer(sender, instance, created, **_):
    if not created:
        return
    link = Link.objects.filter(vehicle_id=instance.vehicle_id).select_related("bus").first()
    if link and instance.km > link.bus.mileage:
        type(link.bus).objects.filter(pk=link.bus_id).update(mileage=instance.km)


def _problem(bus, day) -> str:
    link = Link.objects.filter(bus=bus).select_related("vehicle").first()
    if link is None:
        return ""
    v = link.vehicle
    if v.status != "available":
        return f"Le véhicule {v.plate} est « {v.get_status_display()} » dans la flotte."
    expired = [d.type.name for d in v.documents.select_related("type") if d.expires_on and d.expires_on < day]
    return f"Documents expirés : {', '.join(expired)}." if expired else ""


@receiver(pre_save, sender="omni_passenger_transport.Trip")
def _trip(sender, instance, **_):
    from omni.core.activation import is_enabled
    if instance.status != "scheduled" or not is_enabled("passenger_fleet", instance.entity_id):
        return
    if instance.pk:
        old = type(instance).objects.filter(pk=instance.pk).values("bus_id", "departure").first()
        if old and old["bus_id"] == instance.bus_id and old["departure"] == instance.departure:
            return
    why = _problem(instance.bus, timezone.localtime(instance.departure).date())
    if why:
        raise RuleError("RG03", why, "bus")


def documents(bus) -> list[dict]:
    link = Link.objects.filter(bus=bus).select_related("vehicle").first()
    if link is None:
        return []
    return [{"type": d.type.name, "reference": d.reference, "expires_on": d.expires_on.isoformat() if d.expires_on else None}
            for d in link.vehicle.documents.select_related("type")]


def link_all_action(link: Link, *, actor=None, **_):
    return {"linked": link_all(link.entity_id)}
