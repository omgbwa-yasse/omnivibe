"""RG01 only booked or confirmed appointments are checked in, once; RG02 the patient is found by the appointment
contact (else the record must be created first); RG03 the consultation takes the provider's user as practitioner and
the service and notes as reason; RG04 closing the consultation completes the appointment."""

from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from modules.appointments import services as appt
from modules.appointments.models import Appointment
from modules.hospital.models import Encounter, Patient
from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import assign_number

from .models import Visit

NAME = "hospital_appointments"
OPEN = (Appointment.State.BOOKED, Appointment.State.CONFIRMED)


def _services(entity_id: int) -> list[str]:
    raw = str(get_setting(NAME, "services", entity=entity_id) or "")
    return [s.strip().lower() for s in raw.split(",") if s.strip()]


def patient_of(a: Appointment) -> Patient | None:
    return Patient.objects.filter(entity_id=a.entity_id, contact_id=a.contact_id).first()


@transaction.atomic
def check_in(*, actor, appointment: Appointment) -> Visit:
    ensure_perm(actor, "hospital.add_encounter", entity_id=appointment.entity_id)
    a = Appointment.objects.select_for_update().select_related("service", "provider").get(pk=appointment.pk)
    if Visit.objects.filter(appointment=a).exists():
        raise ValidationError({"appointment": ["Le patient est déjà accueilli pour ce rendez-vous."]})
    if a.state not in OPEN:
        raise ValidationError({"appointment": ["Ce rendez-vous n'est plus ouvert."]})
    p = patient_of(a)
    if p is None:
        raise ValidationError({"patient": ["Aucun dossier patient pour ce contact : créez-le d'abord."]})
    day = timezone.localtime(a.start).date()
    reason = a.service.name + (f" — {a.notes}" if a.notes else "")
    e = Encounter(entity_id=a.entity_id, patient=p, date=day, reason=reason, practitioner=a.provider.user)
    assign_number(e, module="hospital", setting="numbering.encounter_pattern", name="encounter", on=day)
    e.save()
    if a.state == Appointment.State.BOOKED:
        appt.confirm(a, actor=actor)
    v = Visit.objects.create(entity_id=a.entity_id, appointment=a, encounter=e)
    audit.log(
        actor=actor,
        action="hospital_appointments.checked_in",
        obj=e,
        entity_id=a.entity_id,
        data={"appointment": str(a.pk)},
    )
    return v


def on_encounter_closed(event: str, payload: dict) -> None:
    if not is_enabled(NAME, payload.get("entity_id")):
        return
    v = (
        Visit.objects.filter(encounter_id=payload.get("id") or payload.get("object_id"))
        .select_related("appointment")
        .first()
    )
    if v and v.appointment.state in OPEN:
        appt.complete(v.appointment)


def day(entity_id: int, on: dt.date) -> list[dict]:
    tz = timezone.get_current_timezone()
    start = dt.datetime.combine(on, dt.time.min, tzinfo=tz)
    qs = (
        Appointment.objects.filter(entity_id=entity_id, start__gte=start, start__lt=start + dt.timedelta(days=1))
        .exclude(state=Appointment.State.CANCELLED)
        .select_related("service", "provider", "contact")
        .order_by("start")
    )
    names = _services(entity_id)
    visits = {v.appointment_id: v for v in Visit.objects.filter(appointment__in=qs).select_related("encounter")}
    patients = {
        p.contact_id: p for p in Patient.objects.filter(entity_id=entity_id, contact_id__in=[a.contact_id for a in qs])
    }
    out = []
    for a in qs:
        if names and a.service.name.lower() not in names:
            continue
        v, p = visits.get(a.pk), patients.get(a.contact_id)
        out.append(
            {
                "id": str(a.pk),
                "time": timezone.localtime(a.start).strftime("%H:%M"),
                "service": a.service.name,
                "provider": a.provider.name,
                "contact": str(a.contact),
                "state": a.state,
                "state_label": a.get_state_display(),
                "notes": a.notes,
                "patient": {"id": str(p.pk), "number": p.number} if p else None,
                "encounter": {"id": str(v.encounter.pk), "number": v.encounter.number, "status": v.encounter.status}
                if v
                else None,
            }
        )
    return out
