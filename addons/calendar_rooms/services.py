"""Rooms and equipment.

RG01 — a booking takes the times of its calendar event; a resource is never booked twice at the same time
       (requested or confirmed bookings overlap), nor beyond its capacity (rooms), nor when inactive.
RG02 — a protected resource (needs approval) starts "awaiting approval": its approver confirms or refuses;
       otherwise it is confirmed at once. The room's name becomes the event's location when it has none.
RG03 — the event follows its bookings: cancelled → bookings cancelled; moved → bookings moved, and refused
       when the new time collides (event calendar_rooms.conflict for the organiser).
RG04 — `free(resource, start, end)` and `GET calendar_rooms/availability?entity=&start=&end=` list free resources.
"""
from __future__ import annotations

import datetime as dt

from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.http import JsonResponse
from django.utils.dateparse import parse_datetime

from omni.sector import RuleError, emit, transition

from .models import Booking, Resource

B = Booking.State
LIVE = (B.REQUESTED, B.CONFIRMED)


def _clash(resource, start, end, exclude=None):
    qs = Booking.objects.filter(resource=resource, state__in=LIVE, start__lt=end, end__gt=start)
    return qs.exclude(pk=exclude) if exclude else qs


def free(resource, start: dt.datetime, end: dt.datetime) -> bool:
    return resource.is_active and not _clash(resource, start, end).exists()


@receiver(pre_save, sender=Booking)
def _check(sender, instance: Booking, **_):
    if instance.pk:
        return
    b, r, ev = instance, instance.resource, instance.event
    if ev.entity_id != r.entity_id or b.entity_id != r.entity_id:
        raise RuleError("RG01", "The resource and the event belong to the same entity.")
    if ev.status == "cancelled":
        raise RuleError("RG01", "This event is cancelled.", "event")
    if not r.is_active:
        raise RuleError("RG01", "This resource is unavailable.", "resource")
    b.start, b.end = ev.start, ev.end
    if r.kind == Resource.Kind.ROOM and r.capacity and b.attendees > r.capacity:
        raise RuleError("RG01", f"The room holds {r.capacity} people.", "attendees")
    if _clash(r, b.start, b.end).exists():
        raise RuleError("RG01", f"« {r.name} » is already booked at that time.", "resource")
    b.state = B.REQUESTED if r.needs_approval else B.CONFIRMED
    if r.kind == Resource.Kind.ROOM and not ev.location:
        type(ev).objects.filter(pk=ev.pk).update(location=r.name[:200])


def confirm(b: Booking, *, actor=None, **_):
    if b.resource.approver_id and actor is not None and actor.pk != b.resource.approver_id:
        raise RuleError("RG02", "Only the resource's approver confirms.")
    transition(b, B.CONFIRMED, allowed=(B.REQUESTED,), action="confirm")
    b.save()
    emit("calendar_rooms.confirmed", b, resource=b.resource.name, recipient_ids=[b.event.organizer_id],
         title=f"{b.resource.name} : réservation confirmée")
    return b


def refuse(b: Booking, *, actor=None, reason: str = "", **_):
    if b.resource.approver_id and actor is not None and actor.pk != b.resource.approver_id:
        raise RuleError("RG02", "Only the resource's approver refuses.")
    transition(b, B.REFUSED, allowed=(B.REQUESTED,), action="refuse")
    b.refusal_reason = reason[:300]
    b.save()
    emit("calendar_rooms.refused", b, resource=b.resource.name, recipient_ids=[b.event.organizer_id],
         title=f"{b.resource.name} : réservation refusée")
    return b


def cancel(b: Booking, *, actor=None, **_):
    transition(b, B.CANCELLED, allowed=LIVE, action="cancel")
    b.save()
    return b


def _event_id(payload: dict):
    import uuid
    try:
        return uuid.UUID(str(payload.get("event_id")))
    except (TypeError, ValueError):
        return None  # not a calendar event of this module: nothing booked on it


def on_event_cancelled(event: str, payload: dict) -> None:
    if (eid := _event_id(payload)) is not None:
        Booking.objects.filter(event_id=eid, state__in=LIVE).update(state=B.CANCELLED)


def on_event_updated(event: str, payload: dict) -> None:
    from modules.calendar.models import Event
    eid = _event_id(payload)
    ev = Event.objects.filter(pk=eid).first() if eid else None
    if ev is None:
        return
    for b in Booking.objects.filter(event=ev, state__in=LIVE).select_related("resource"):
        if (b.start, b.end) == (ev.start, ev.end):
            continue
        if _clash(b.resource, ev.start, ev.end, exclude=b.pk).exists():
            Booking.objects.filter(pk=b.pk).update(state=B.REFUSED, refusal_reason="Conflit après déplacement")
            emit("calendar_rooms.conflict", b, resource=b.resource.name, recipient_ids=[ev.organizer_id],
                 title=f"{b.resource.name} n'est plus libre au nouvel horaire")
        else:
            Booking.objects.filter(pk=b.pk).update(start=ev.start, end=ev.end)


def availability_view(request):
    from omni.core.permissions import has_perm
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    try:
        entity_id = int(request.GET.get("entity") or 0)
    except ValueError:
        entity_id = 0
    start, end = parse_datetime(request.GET.get("start", "")), parse_datetime(request.GET.get("end", ""))
    if not entity_id or not has_perm(request.user, "calendar_rooms.view", entity_id=entity_id):
        return JsonResponse({"detail": "forbidden"}, status=403)
    if not start or not end or end <= start:
        return JsonResponse({"detail": "start < end expected"}, status=400)
    return JsonResponse({"results": [{"id": r.pk, "name": r.name, "kind": r.kind, "capacity": r.capacity}
                                     for r in Resource.objects.filter(entity_id=entity_id, is_active=True)
                                     if free(r, start, end)]})
