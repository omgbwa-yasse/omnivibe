"""Module 11 Rendez-vous. Public interface: book(...), confirm, complete, cancel, free_slots(...).

RG01 a booking falls inside the provider's weekly availability; RG02 no overlap with another active
appointment of the provider (buffer P02 included); RG03 booked at least P01 minutes ahead;
RG04 the provider offers the service; RG05 only future, not done appointments can be cancelled.
"""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import RuleError, emit, transition

from .models import Appointment, Availability, BookableService, Provider

A = Appointment.State
ACTIVE = (A.BOOKED, A.CONFIRMED)


def _fits(provider: Provider, start: dt.datetime, end: dt.datetime) -> bool:
    local_s, local_e = timezone.localtime(start), timezone.localtime(end)
    if local_s.date() != local_e.date():
        return False
    return Availability.objects.filter(provider=provider, weekday=local_s.weekday(), start__lte=local_s.time(),
                                       end__gte=local_e.time()).exists()


def _overlaps(provider: Provider, start, end, exclude=None) -> bool:
    buffer = dt.timedelta(minutes=int(get_setting("appointments", "booking.buffer_minutes",
                                                  entity=provider.entity_id)))
    qs = Appointment.objects.filter(provider=provider, state__in=ACTIVE, start__lt=end + buffer,
                                    end__gt=start - buffer)
    if exclude is not None:
        qs = qs.exclude(pk=exclude.pk)
    return qs.exists()


@transaction.atomic
def book(*, provider: Provider, service: BookableService, contact, start: dt.datetime, actor=None,
         notes: str = "") -> Appointment:
    Provider.objects.select_for_update().get(pk=provider.pk)
    if not provider.services.filter(pk=service.pk).exists():
        raise RuleError("RG04", "Ce prestataire n'assure pas ce service.")
    end = start + dt.timedelta(minutes=service.duration_minutes)
    notice = int(get_setting("appointments", "booking.min_notice_minutes", entity=provider.entity_id))
    if start < timezone.now() + dt.timedelta(minutes=notice):
        raise RuleError("RG03", "Délai de réservation insuffisant.", "start")
    if not _fits(provider, start, end):
        raise RuleError("RG01", "Créneau hors des disponibilités du prestataire.", "start")
    if _overlaps(provider, start, end):
        raise RuleError("RG02", "Créneau déjà occupé.", "start")
    a = Appointment.objects.create(entity=provider.entity, provider=provider, service=service, contact=contact,
                                   start=start, end=end, notes=notes, created_by=actor)
    emit("appointment.booked", a)
    return a


def free_slots(*, provider: Provider, service: BookableService, day: dt.date, step_minutes: int = 15) -> list:
    out = []
    tz = timezone.get_current_timezone()
    for av in Availability.objects.filter(provider=provider, weekday=day.weekday()):
        t = dt.datetime.combine(day, av.start, tzinfo=tz)
        last = dt.datetime.combine(day, av.end, tzinfo=tz) - dt.timedelta(minutes=service.duration_minutes)
        while t <= last:
            end = t + dt.timedelta(minutes=service.duration_minutes)
            if t > timezone.now() and not _overlaps(provider, t, end):
                out.append(t)
            t += dt.timedelta(minutes=step_minutes)
    return out


def confirm(a: Appointment, *, actor=None) -> Appointment:
    transition(a, A.CONFIRMED, allowed={A.BOOKED}, action="confirm")
    a.save(update_fields=["state", "updated_at"])
    emit("appointment.confirmed", a)
    return a


def complete(a: Appointment, *, actor=None) -> Appointment:
    transition(a, A.DONE, allowed=ACTIVE, action="complete")
    a.save(update_fields=["state", "updated_at"])
    emit("appointment.done", a)
    return a


def no_show(a: Appointment, *, actor=None) -> Appointment:
    transition(a, A.NO_SHOW, allowed=ACTIVE, action="no_show")
    a.save(update_fields=["state", "updated_at"])
    return a


def cancel(a: Appointment, *, reason: str = "", actor=None) -> Appointment:
    transition(a, A.CANCELLED, allowed=ACTIVE, action="cancel")
    a.cancel_reason = reason
    a.save(update_fields=["state", "cancel_reason", "updated_at"])
    emit("appointment.cancelled", a)
    return a
