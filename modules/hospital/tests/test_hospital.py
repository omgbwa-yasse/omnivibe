"""Module 39: patients, consultation cycle, allergy check, admission and beds, billing split, isolation."""
import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.hospital import defaults
from modules.hospital import services as s
from modules.hospital.models import Admission, Bed, Encounter, MedicalAct, Patient, Prescription, Ward
from modules.hospital.workflows import admission_flow, bed_flow, encounter_flow
from omni.core.errors import InvalidTransition
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("hospital")
    defaults.install(w.a)
    w.insurer = contact(w.a, "Assurances Santé SA", kind="organization")
    w.pat = Patient.objects.create(entity=w.a, number="PAT-T-1", contact=contact(w.a, "Awa Ngono", kind="person"),
                                   birth_date=dt.date(1990, 5, 1), sex="f", allergies="Pénicilline",
                                   insurer=w.insurer, coverage_percent=Decimal("80"), policy_number="POL-9")
    w.ward = Ward.objects.get(entity=w.a, code="medicine")
    w.bed = Bed.objects.create(entity=w.a, ward=w.ward, code="M-01")
    w.enc = Encounter.objects.create(entity=w.a, number="CS-T-1", patient=w.pat, date=timezone.localdate(),
                                     reason="Fièvre")
    return w


def test_contract_defaults(w):
    assert_contract("hospital")
    assert_defaults_idempotent("hospital", w.a)
    assert Ward.objects.filter(entity=w.a).count() == 6


def test_rg01_patient_checks(w):
    p = Patient(entity=w.a, contact=w.pat.contact, birth_date=timezone.localdate() + dt.timedelta(days=1), sex="m")
    with pytest.raises(Exception, match="RG01"):
        s.validate_patient(p)
    p.birth_date, p.coverage_percent = dt.date(2000, 1, 1), Decimal("50")
    with pytest.raises(Exception, match="RG01"):
        s.validate_patient(p)


def test_rg06_allergy_and_rg05_closed(w):
    rx = Prescription(entity=w.a, encounter=w.enc, drug="Pénicilline G 1 MUI", dosage="2/j")
    with pytest.raises(Exception, match="RG06"):
        s.validate_prescription(rx)
    rx.allergy_override = True
    s.validate_prescription(rx)
    ok = Prescription(entity=w.a, encounter=w.enc, drug="Paracétamol 500 mg", dosage="3/j")
    s.validate_prescription(ok)
    ok.save()
    w.enc.diagnosis = "Paludisme simple"
    w.enc.save()
    encounter_flow.run(w.enc, "close", actor=w.manager)
    with pytest.raises(Exception, match="RG05"):
        s.validate_prescription(Prescription(entity=w.a, encounter=Encounter.objects.get(pk=w.enc.pk),
                                             drug="Coartem", dosage="x"))


def test_consultation_cycle_and_rg10_split(w):
    with pytest.raises(Exception, match="RG02"):
        encounter_flow.run(w.enc, "close", actor=w.manager)
    Encounter.objects.filter(pk=w.enc.pk).update(diagnosis="Paludisme", icd10="B54")
    MedicalAct.objects.create(entity=w.a, encounter=w.enc, kind="exam", description="TDR paludisme",
                              date=w.enc.date, unit_price=Decimal("2000"))
    e = encounter_flow.run(w.enc, "close", actor=w.manager)
    assert e.acts.filter(kind="consultation").count() == 1 and e.total == Decimal("7000")   # P05 5000 + 2000
    e = encounter_flow.run(e, "bill", actor=w.manager)
    assert e.insurer_share == Decimal("5600.00")
    assert e.invoice.customer_id == w.pat.contact_id and e.invoice.state == "posted"
    with pytest.raises(InvalidTransition):
        encounter_flow.run(e, "cancel", actor=w.manager, data={"reason": "x"})
    with pytest.raises(Exception, match="RG07"):
        s.validate_act(MedicalAct(entity=w.a, encounter=e, kind="drug", description="x", unit_price=1))
    rec = s.patient_record(w.pat)
    assert rec["encounters"][0]["icd10"] == "B54"


def test_admission_beds_rg03_rg04_rg09(w):
    a = Admission(entity=w.a, number="HOS-T-1", patient=w.pat, bed=w.bed,
                  admitted_on=timezone.localdate() - dt.timedelta(days=3), reason="Observation")
    s.validate_admission(a)
    a.save()
    assert Bed.objects.get(pk=w.bed.pk).status == "occupied"
    other = Bed.objects.create(entity=w.a, ward=w.ward, code="M-02")
    with pytest.raises(Exception, match="RG03"):
        s.validate_admission(Admission(entity=w.a, patient=w.pat, bed=w.bed, admitted_on=a.admitted_on, reason="x"))
    with pytest.raises(Exception, match="RG04"):
        s.validate_admission(Admission(entity=w.a, patient=w.pat, bed=other, admitted_on=a.admitted_on, reason="x"))
    a = admission_flow.run(a, "discharge", actor=w.manager)
    stay = a.acts.get(kind="stay")
    assert stay.quantity == 3 and stay.unit_price == Decimal("15000") and a.total == Decimal("45000")   # P04
    bed = Bed.objects.get(pk=w.bed.pk)
    assert bed.status == "cleaning"
    assert bed_flow.run(bed, "clean", actor=w.manager).status == "available"
    a = admission_flow.run(a, "bill", actor=w.manager)
    assert a.insurer_share == Decimal("36000.00") and a.status == "billed"
    assert {r["ward"]: r["beds"] for r in s.occupancy(entity_id=w.a.pk)}[str(w.ward)] == 2


def test_cancel_admission_frees_bed(w):
    a = Admission(entity=w.a, patient=w.pat, bed=w.bed, admitted_on=timezone.localdate(), reason="x")
    s.validate_admission(a)
    a.save()
    admission_flow.run(a, "cancel", actor=w.manager, data={"reason": "Erreur"})
    assert Bed.objects.get(pk=w.bed.pk).status == "available"


def test_api_numbering_and_isolation(w):
    r = w.api.post("/api/v1/hospital/patients", {"entity_id": w.a.pk, "contact_id": w.pat.contact_id,
                                                  "birth_date": "1985-02-03", "sex": "m"}, format="json")
    assert r.status_code == 201 and r.json()["number"].startswith("PAT-")
    assert w.api_nobody.get("/api/v1/hospital/patients").json()["total"] == 0
    assert w.api_b.get(f"/api/v1/hospital/patients/{w.pat.pk}").status_code == 404
