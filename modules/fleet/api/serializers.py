"""Read shapes of module 36. Recipient details and signature only for dispatchers and the round's driver."""
from __future__ import annotations

from django.utils import timezone

from ..models import Delivery, Driver, Round, Vehicle
from ..selectors import (
    capacity,
    delivery_actions,
    document_problems,
    documents_in_force,
    is_dispatcher,
    load,
    round_actions,
    service_due,
    vehicle_actions,
)


def _name(u) -> str | None:
    return (u.get_full_name() or u.username) if u else None


def driver_row(d: Driver) -> dict:
    return {"id": str(d.id), "user_id": d.user_id, "name": d.name, "licence_number": d.licence_number,
            "licence_categories": d.licence_categories, "licence_expires_on": d.licence_expires_on,
            "licence_expired": bool(d.licence_expires_on and d.licence_expires_on < timezone.localdate()),
            "phone": d.phone, "is_active": d.is_active}


def vehicle_row(v: Vehicle) -> dict:
    today = timezone.localdate()
    return {"id": str(v.id), "entity_id": v.entity_id, "plate": v.plate, "type_id": v.type_id,
            "type_label": v.type.label(), "make": v.make, "model": v.model, "status": v.status,
            "status_reason": v.status_reason, "odometer": v.odometer, "unit_name": v.unit.name if v.unit_id else None,
            "default_driver": v.default_driver.name if v.default_driver_id else None,
            "document_problems": document_problems(v, today) if v.status != Vehicle.Status.RETIRED else []}


def vehicle_detail(v: Vehicle, user) -> dict:
    today = timezone.localdate()
    max_kg, max_m3 = capacity(v)
    return {**vehicle_row(v), "year": v.year, "vin": v.vin, "energy": v.energy, "capacity_kg": v.capacity_kg,
            "capacity_m3": v.capacity_m3, "effective_capacity_kg": max_kg, "effective_capacity_m3": max_m3,
            "reference_consumption": v.reference_consumption, "unit_id": v.unit_id,
            "default_driver_id": str(v.default_driver_id) if v.default_driver_id else None,
            "retired_on": v.retired_on,
            "documents": [{"id": str(d.id), "type_id": d.type_id, "type": d.type.label(), "mandatory": d.type.mandatory,
                           "reference": d.reference, "issuer": d.issuer, "issued_on": d.issued_on,
                           "expires_on": d.expires_on, "cost": d.cost,
                           "expired": bool(d.expires_on and d.expires_on < today)}
                          for d in documents_in_force(v).values()],
            "services": [{"id": str(s.id), "label": s.label, "interval_km": s.interval_km,
                          "interval_months": s.interval_months, "last_done_on": s.last_done_on,
                          "last_done_km": s.last_done_km, "next_due_km": s.next_due_km, "next_due_on": s.next_due_on,
                          "due": service_due(s, today)} for s in v.services.filter(is_active=True)],
            "fuel": [{"id": str(f.id), "on": f.on, "litres": f.litres, "amount": f.amount, "odometer": f.odometer,
                      "full_tank": f.full_tank, "consumption": f.consumption, "anomaly": f.anomaly,
                      "station": f.station} for f in v.fuel.all()[:20]],
            "expenses": [{"id": str(e.id), "on": e.on, "kind": e.kind, "amount": e.amount, "label": e.label}
                         for e in v.expenses.all()[:20]],
            "incidents": [{"id": str(i.id), "at": i.at, "kind": i.kind, "severity": i.severity,
                           "liability": i.liability, "description": i.description, "cost": i.cost,
                           "status": i.status, "driver": _name(i.driver), "closing_note": i.closing_note}
                          for i in v.incidents.select_related("driver")[:20]],
            "readings": [{"at": r.at, "km": r.km, "source": r.source} for r in v.readings.all()[:10]],
            "allowed_actions": vehicle_actions(user, v)}


def _full(user, d: Delivery) -> bool:
    return is_dispatcher(user, d.entity_id) or (bool(d.round_id) and d.round.driver.user_id == user.pk)


def delivery_row(d: Delivery, user) -> dict:
    full = _full(user, d)
    return {"id": str(d.id), "entity_id": d.entity_id, "number": d.number, "recipient_name": d.recipient_name,
            "address": d.address if full else "", "zone": d.zone.label() if d.zone_id else None,
            "planned_on": d.planned_on, "window": d.window, "packages": d.packages, "weight_kg": d.weight_kg,
            "volume_m3": d.volume_m3, "status": d.status, "round_id": str(d.round_id) if d.round_id else None,
            "round_number": d.round.number if d.round_id else None, "sequence": d.sequence, "attempts": d.attempts,
            "origin": d.origin}


def delivery_detail(d: Delivery, user) -> dict:
    full = _full(user, d)
    return {**delivery_row(d, user), "recipient_phone": d.recipient_phone if full else "",
            "contact_id": str(d.contact_id) if d.contact_id else None,
            "zone_id": d.zone_id, "instructions": d.instructions, "tracking_code": d.tracking_code if full else "",
            "delivered_at": d.delivered_at, "received_by": d.received_by,
            "signature_image": d.signature_image if full else "", "proof_hash": d.proof_hash,
            "failure_reason": d.failure_reason, "failure_note": d.failure_note,
            "events": [{"at": e.at, "actor": _name(e.actor), "status": e.status, "text": e.text}
                       for e in d.events.select_related("actor")],
            "allowed_actions": delivery_actions(user, d)}


def round_row(r: Round) -> dict:
    counts = {s: 0 for s in Delivery.Status.values}
    for s in r.deliveries.values_list("status", flat=True):
        counts[s] += 1
    return {"id": str(r.id), "entity_id": r.entity_id, "number": r.number, "date": r.date, "status": r.status,
            "vehicle_id": str(r.vehicle_id), "plate": r.vehicle.plate, "driver_id": str(r.driver_id),
            "driver": r.driver.name, "start_km": r.start_km, "end_km": r.end_km,
            "deliveries": sum(counts.values()) - counts["cancelled"], "delivered": counts["delivered"],
            "failed": counts["failed"]}


def round_detail(r: Round, user) -> dict:
    weight, volume = load(r)
    max_kg, max_m3 = capacity(r.vehicle)
    return {**round_row(r), "notes": r.notes, "started_at": r.started_at, "completed_at": r.completed_at,
            "weight_kg": weight, "volume_m3": volume, "capacity_kg": max_kg, "capacity_m3": max_m3,
            "vehicle_odometer": r.vehicle.odometer,
            "stops": [delivery_detail(d, user) for d in r.deliveries.select_related("zone", "round__driver__user")
                      .exclude(status=Delivery.Status.CANCELLED).order_by("sequence")],
            "allowed_actions": round_actions(user, r)}
