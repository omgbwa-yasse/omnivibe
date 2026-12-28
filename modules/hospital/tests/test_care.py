"""Module 39 care sub-domains: maternity, vaccination calendar, imaging report, operating theatre."""
import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.hospital import care as c
from modules.hospital import defaults
from modules.hospital.models import (
    AntenatalVisit,
    Delivery,
    Encounter,
    ImagingModality,
    ImagingRequest,
    Newborn,
    OperatingRoom,
    Patient,
    Pregnancy,
    Surgery,
    Vaccination,
    Vaccine,
)
from modules.hospital.workflows import imaging_flow, surgery_flow
from omni.testing import contact
from omni.vertical_testing import world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("hospital")
    defaults.install(w.a)
    w.mum = Patient.objects.create(entity=w.a, number="PAT-1", contact=contact(w.a, "Awa", kind="person"),
                                   birth_date=dt.date(1995, 1, 1), sex="f")
    w.man = Patient.objects.create(entity=w.a, number="PAT-2", contact=contact(w.a, "Paul", kind="person"),
                                   birth_date=dt.date(1990, 1, 1), sex="m")
    return w


def save(obj, validate):
    validate(obj)
    obj.save()
    return obj


def test_rg20_to_rg23_maternity(w):
    today = timezone.localdate()
    with pytest.raises(Exception, match="RG20"):
        c.validate_pregnancy(Pregnancy(entity=w.a, patient=w.man, last_period=today))
    preg = save(Pregnancy(entity=w.a, patient=w.mum, last_period=today - dt.timedelta(days=200)), c.validate_pregnancy)
    assert preg.due_date == preg.last_period + dt.timedelta(days=280)
    with pytest.raises(Exception, match="RG20"):
        c.validate_pregnancy(Pregnancy(entity=w.a, patient=w.mum, last_period=today))
    v = save(AntenatalVisit(entity=w.a, pregnancy=preg, date=today), c.validate_visit)
    assert v.rank == 1 and v.weeks == Decimal("28.6") and v.next_visit == today + dt.timedelta(days=28)
    d = save(Delivery(entity=w.a, pregnancy=preg, date=timezone.now()), c.validate_delivery)
    assert Pregnancy.objects.get(pk=preg.pk).status == "delivered"
    baby = save(Newborn(entity=w.a, delivery=d, sex="f", weight_g=3200, apgar_1=8, apgar_5=9), c.validate_newborn)
    assert baby.patient and baby.patient.birth_date == today
    with pytest.raises(Exception, match="RG23"):
        c.validate_newborn(Newborn(entity=w.a, delivery=d, sex="m", weight_g=3000, apgar_1=11))


def test_rg24_vaccination_order_next_due_and_card(w):
    child = Patient.objects.create(entity=w.a, number="PAT-3", contact=w.mum.contact, sex="m",
                                   birth_date=timezone.localdate() - dt.timedelta(days=80))
    penta = Vaccine.objects.get(entity=w.a, code="penta")
    with pytest.raises(Exception, match="RG24"):
        c.validate_vaccination(Vaccination(entity=w.a, patient=child, vaccine=penta, dose_number=2,
                                           date=timezone.localdate()))
    v = save(Vaccination(entity=w.a, patient=child, vaccine=penta, dose_number=1,
                         date=child.birth_date + dt.timedelta(days=42)), c.validate_vaccination)
    assert v.next_due == child.birth_date + dt.timedelta(days=70)
    card = c.vaccination_card(child)
    states = {(r["vaccine"], r["dose"]): r["state"] for r in card["doses"]}
    assert states[("Pentavalent (DTC-HepB-Hib)", 1)] == "given"
    assert states[("BCG", 1)] == "overdue" and states[("Rougeole-rubéole", 1)] == "upcoming"
    assert any(r["patient_id"] == child.pk for r in c.overdue_vaccinations(entity_id=w.a.pk))


def test_rg26_rg27_imaging_report_billed(w):
    enc = Encounter.objects.create(entity=w.a, number="CS-1", patient=w.man, date=timezone.localdate(), reason="Toux")
    req = ImagingRequest.objects.create(entity=w.a, patient=w.man, encounter=enc, exam="Thorax face",
                                        modality=ImagingModality.objects.get(entity=w.a, code="radio"))
    req = imaging_flow.run(req, "perform", actor=w.manager)
    with pytest.raises(Exception, match="RG27"):
        imaging_flow.run(req, "report", actor=w.manager)
    ImagingRequest.objects.filter(pk=req.pk).update(report="Pas d'opacité.", conclusion="Normal")
    req = imaging_flow.run(req, "report", actor=w.manager)
    assert req.status == "reported" and req.radiologist == w.manager
    assert Encounter.objects.get(pk=enc.pk).total == Decimal("10000.00")
    req.report = "modifié"
    with pytest.raises(Exception, match="RG26"):
        c.validate_imaging(req)


def test_rg30_to_rg32_theatre(w):
    room = OperatingRoom.objects.get(entity=w.a, code="bloc1")
    at = timezone.now() + dt.timedelta(days=1)
    s1 = save(Surgery(entity=w.a, patient=w.man, room=room, procedure="Appendicectomie", planned_at=at,
                      planned_minutes=60), c.validate_surgery)
    with pytest.raises(Exception, match="RG30"):      # 60 min + 30 min turnover
        c.validate_surgery(Surgery(entity=w.a, patient=w.mum, room=room, procedure="Césarienne",
                                   planned_at=at + dt.timedelta(minutes=80)))
    c.validate_surgery(Surgery(entity=w.a, patient=w.mum, room=room, procedure="Césarienne",
                               planned_at=at + dt.timedelta(minutes=95)))
    with pytest.raises(Exception, match="RG31"):
        surgery_flow.run(s1, "start", actor=w.manager)
    Surgery.objects.filter(pk=s1.pk).update(sign_in=True)
    s1 = surgery_flow.run(s1, "start", actor=w.manager)
    with pytest.raises(Exception, match="RG32"):
        surgery_flow.run(s1, "finish", actor=w.manager)
    Surgery.objects.filter(pk=s1.pk).update(time_out=True, sign_out=True, operative_report="RAS")
    assert surgery_flow.run(s1, "finish", actor=w.manager).status == "done"
    assert len(c.theatre_schedule(entity_id=w.a.pk, day=timezone.localtime(at).date())) == 1


def test_api_and_isolation(w):
    r = w.api.get("/api/v1/hospital/vaccination-schedule")
    assert r.json()["total"] == 18
    assert w.api_b.get("/api/v1/hospital/pregnancies").json()["total"] == 0
