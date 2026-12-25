"""Add-on hospital_appointments: RG01–RG04."""

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from addons.hospital_appointments import services as s
from addons.hospital_appointments.models import Visit
from modules.appointments.models import Appointment, BookableService, Provider
from modules.hospital import defaults
from modules.hospital.models import Patient
from modules.hospital.workflows import encounter_flow
from omni.core.permissions import PermissionDenied
from omni.testing import contact
from omni.vertical_testing import client, world

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    w = world("hospital", "appointments")
    defaults.install(w.a)
    w.awa = contact(w.a, "Awa Ngono", kind="person")
    w.pat = Patient.objects.create(entity=w.a, number="PAT-1", contact=w.awa, birth_date=dt.date(1990, 5, 1), sex="f")
    w.svc = BookableService.objects.create(entity=w.a, name="Consultation générale", duration_minutes=20)
    w.doc = Provider.objects.create(entity=w.a, name="Dr Ekané", user=w.manager)
    start = timezone.now().replace(hour=9, minute=0, second=0, microsecond=0)
    w.rdv = Appointment.objects.create(
        entity=w.a,
        contact=w.awa,
        service=w.svc,
        provider=w.doc,
        start=start,
        end=start + dt.timedelta(minutes=20),
        notes="Toux",
    )
    w.stranger = Appointment.objects.create(
        entity=w.a,
        contact=contact(w.a, "Paul Inconnu", kind="person"),
        service=w.svc,
        provider=w.doc,
        start=start + dt.timedelta(hours=1),
        end=start + dt.timedelta(hours=1, minutes=20),
    )
    return w


def test_rg01_rg03_check_in_opens_consultation(w):
    v = s.check_in(actor=w.manager, appointment=w.rdv)
    e = v.encounter
    assert e.patient == w.pat and e.practitioner == w.manager and e.reason == "Consultation générale — Toux"
    assert e.number and Appointment.objects.get(pk=w.rdv.pk).state == "confirmed"
    with pytest.raises(ValidationError):
        s.check_in(actor=w.manager, appointment=w.rdv)
    with pytest.raises(PermissionDenied):
        s.check_in(actor=w.nobody, appointment=w.stranger)


def test_rg02_patient_needed(w):
    with pytest.raises(ValidationError, match="dossier patient"):
        s.check_in(actor=w.manager, appointment=w.stranger)


def test_rg04_closing_completes(w, django_capture_on_commit_callbacks):
    v = s.check_in(actor=w.manager, appointment=w.rdv)
    from modules.hospital.models import Encounter

    Encounter.objects.filter(pk=v.encounter.pk).update(diagnosis="Bronchite", icd10="J20")
    with django_capture_on_commit_callbacks(execute=True):
        encounter_flow.run(Encounter.objects.get(pk=v.encounter.pk), "close", actor=w.manager)
    assert Appointment.objects.get(pk=w.rdv.pk).state == "done"


def test_day_and_api(w):
    rows = s.day(w.a.id, timezone.localtime(w.rdv.start).date())
    assert [r["contact"] for r in rows] == ["Awa Ngono", "Paul Inconnu"] and rows[1]["patient"] is None
    r = w.api.post(f"/api/v1/hospital_appointments/appointments/{w.rdv.pk}/check_in", {}, format="json")
    assert r.status_code == 200 and r.json()["encounter"]["number"]
    assert Visit.objects.count() == 1
    on = timezone.localtime(w.rdv.start).date().isoformat()
    assert w.api.get(f"/api/v1/hospital_appointments/day?entity={w.a.id}&date={on}").json()["items"][0]["encounter"]
    assert w.api_b.get(f"/api/v1/hospital_appointments/day?entity={w.a.id}").status_code == 403
    assert client(w.nobody).post(
        f"/api/v1/hospital_appointments/appointments/{w.stranger.pk}/check_in", {}, format="json"
    ).status_code in (403, 404)
