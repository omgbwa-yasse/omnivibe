"""Add-on appointments_sms — RG01 confirmation when booked (P03); RG02 one reminder P02 hours before the start, for a
booked or confirmed appointment still to come; RG03 a cancellation is announced if a message was already sent;
RG04 one message per appointment and kind, a missing phone is recorded, never retried in a loop."""
from __future__ import annotations

import datetime as dt
from string import Formatter

from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.appointments.models import Appointment
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import AppointmentMessage as M

NAME = "appointments_sms"
FIELDS = {"name", "service", "date", "time", "provider"}


def _conf(key: str, entity_id: int):
    return get_setting(NAME, key, entity=entity_id)


def values(a: Appointment) -> dict:
    start = timezone.localtime(a.start)
    return {"name": a.contact.name, "service": a.service.name, "date": start.strftime("%d/%m/%Y"),
            "time": start.strftime("%H:%M"), "provider": a.provider.name}


def render(template: str, a: Appointment) -> str:
    """Unknown variables are left as typed instead of failing the sending."""
    v = values(a)
    out = []
    for literal, field, _spec, _conv in Formatter().parse(template or ""):
        out.append(literal)
        if field is not None:
            out.append(v[field] if field in FIELDS else "{" + field + "}")
    return "".join(out)


def body(a: Appointment, kind: str) -> str:
    v = values(a)
    if kind == M.Kind.CONFIRMATION:
        return f"Rendez-vous confirmé : {v['service']} le {v['date']} à {v['time']} avec {v['provider']}."
    if kind == M.Kind.CANCELLATION:
        return f"Votre rendez-vous {v['service']} du {v['date']} à {v['time']} est annulé."
    return render(str(_conf("reminder_text", a.entity_id)), a)


def send(a: Appointment, kind: str) -> M | None:
    """RG04 — at most one message per appointment and kind."""
    from addons.notifications_sms_whatsapp import services as sms

    if M.objects.filter(appointment=a, kind=kind).exists():
        return None
    phone = a.contact.phone or ""
    try:
        with transaction.atomic():
            row = M.objects.create(entity_id=a.entity_id, appointment=a, kind=kind, body=body(a, kind)[:480])
    except IntegrityError:
        return None
    if not phone:
        row.state, row.error = M.State.NO_PHONE, "Aucun numéro de téléphone pour ce contact."
    else:
        msg = sms.send(entity_id=a.entity_id, phone=phone, body=row.body, channel=str(_conf("channel", a.entity_id)),
                       source="appointments")
        row.phone, row.message_id = msg.phone, msg.pk
        row.state, row.error = (M.State.SENT, "") if msg.status == "sent" else (M.State.FAILED, msg.error[:255])
    row.save()
    return row


def _appointment(payload: dict) -> Appointment | None:
    eid = payload.get("entity_id")
    if not is_enabled(NAME, eid):
        return None
    return Appointment.objects.filter(pk=payload.get("id"), entity_id=eid).select_related(
        "contact", "service", "provider").first()


def on_booked(event: str, payload: dict) -> None:
    a = _appointment(payload)
    if a is not None and _conf("send_confirmation", a.entity_id):
        send(a, M.Kind.CONFIRMATION)


def on_cancelled(event: str, payload: dict) -> None:
    a = _appointment(payload)
    if a is not None and M.objects.filter(appointment=a, state=M.State.SENT).exists():
        send(a, M.Kind.CANCELLATION)


def due_reminders(now: dt.datetime | None = None) -> int:
    """RG02 — run every quarter of an hour."""
    now = now or timezone.now()
    sent = 0
    qs = Appointment.objects.filter(state__in=("booked", "confirmed"), start__gt=now,
                                    start__lte=now + dt.timedelta(hours=168)).select_related(
        "contact", "service", "provider")
    for a in qs.exclude(pk__in=M.objects.filter(kind=M.Kind.REMINDER).values("appointment_id")):
        if not is_enabled(NAME, a.entity_id):
            continue
        if a.start <= now + dt.timedelta(hours=int(_conf("hours_before", a.entity_id))):
            row = send(a, M.Kind.REMINDER)
            sent += bool(row and row.state == M.State.SENT)
    return sent
