"""Module 41: prescription rules, FEFO lots and expiry, controlled register, insurer share, isolation."""
import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.pharmacy import services as s
from modules.pharmacy.models import (
    ControlledRegister,
    Dispensation,
    DispensationLine,
    Medicine,
    Prescription,
    PrescriptionLine,
)
from modules.pharmacy.workflows import dispensation_flow
from modules.stock.services import available, get_lot
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, product, stock_in, world

TODAY = timezone.localdate


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("pharmacy")
    w.patient = contact(w.a, "Marie Owona", kind="person")
    w.insurer = contact(w.a, "Mutuelle Santé", kind="organization")
    w.para = Medicine.objects.create(entity=w.a, product=product(w.a, "Doliprane 500", price="500"),
                                     inn="Paracétamol", form="tablet", strength="500 mg")
    w.amox = Medicine.objects.create(entity=w.a, product=product(w.a, "Amoxicilline 1 g", price="2000"),
                                     inn="Amoxicilline", form="tablet", prescription_required=True)
    w.morph = Medicine.objects.create(entity=w.a, product=product(w.a, "Morphine 10 mg", price="3000"),
                                      inn="Morphine", form="injection", controlled=True)
    for med, code, days, qty in [(w.para, "OLD", -5, 10), (w.para, "SOON", 20, 3), (w.para, "LATE", 300, 50),
                                 (w.amox, "A1", 200, 10), (w.morph, "M1", 200, 5)]:
        stock_in(w.a, med.product, qty, lot=get_lot(w.a, med.product, code, expiry_date=TODAY() + dt.timedelta(days)))
    return w


def disp(w, rx=None, patient=None):
    return Dispensation.objects.create(entity=w.a, number=f"DEL-T-{Dispensation.objects.count() + 1}", date=TODAY(),
                                       prescription=rx, patient=patient)


def line(d, med, qty):
    ln = DispensationLine(entity=d.entity, dispensation=d, medicine=med, quantity=Decimal(qty))
    s.validate_line(ln)
    ln.save()
    return ln


def rx_for(w, *items, coverage="0"):
    rx = Prescription.objects.create(entity=w.a, number="ORD-T-1", patient=w.patient, prescriber="Dr Mbida",
                                     prescribed_on=TODAY(), insurer=w.insurer if coverage != "0" else None,
                                     coverage_percent=Decimal(coverage))
    for med, q in items:
        PrescriptionLine.objects.create(entity=w.a, prescription=rx, medicine=med, quantity=Decimal(q))
    return rx


def test_contract_defaults(w):
    assert_contract("pharmacy")
    assert_defaults_idempotent("pharmacy", w.a)


def test_fefo_skips_expired_and_rg04(w):
    picks = s.fefo(w.a.pk, w.para, Decimal("5"))
    assert [(lot.code, q) for lot, q in picks] == [("SOON", 3), ("LATE", 2)]
    with pytest.raises(Exception, match="RG04"):
        s.fefo(w.a.pk, w.para, Decimal("60"))
    rows = s.expiring(entity_id=w.a.pk)
    assert {r["lot"]: r["expired"] for r in rows} == {"OLD": True, "SOON": False}


def test_otc_sale_without_prescription(w):
    d = disp(w, patient=w.patient)
    line(d, w.para, "5")
    d = dispensation_flow.run(d, "dispense", actor=w.manager)
    assert d.total == Decimal("2500.00") and d.invoice.customer_id == w.patient.pk
    assert available(w.para.product) == Decimal("58")          # 63 − 5 (expired lot OLD stays)
    assert DispensationLine.objects.get(dispensation=d).lots[0]["lot"] == "SOON"


def test_rg01_rg05_prescription_rules_and_split(w):
    with pytest.raises(Exception, match="RG01"):
        line(disp(w, patient=w.patient), w.amox, "1")
    rx = rx_for(w, (w.amox, "6"), coverage="70")
    d = disp(w, rx=rx)
    with pytest.raises(Exception, match="RG05"):
        line(d, w.amox, "7")
    with pytest.raises(Exception, match="RG05"):
        line(d, w.para, "1")
    line(d, w.amox, "4")
    d = dispensation_flow.run(d, "dispense", actor=w.manager)
    assert d.total == Decimal("8000.00") and d.insurer_share == Decimal("5600.00")
    assert Prescription.objects.get(pk=rx.pk).status == "partial"
    d2 = disp(w, rx=Prescription.objects.get(pk=rx.pk))
    line(d2, w.amox, "2")
    dispensation_flow.run(d2, "dispense", actor=w.manager)
    assert Prescription.objects.get(pk=rx.pk).status == "dispensed"


def test_rg02_controlled_register(w):
    rx = rx_for(w, (w.morph, "2"))
    d = disp(w, rx=rx)
    line(d, w.morph, "2")
    dispensation_flow.run(d, "dispense", actor=w.manager)
    reg = ControlledRegister.objects.get(entity=w.a)
    assert reg.lot == "M1" and reg.patient_id == w.patient.pk and reg.prescription_number == "ORD-T-1"


def test_rg06_old_prescription(w):
    rx = Prescription(entity=w.a, patient=w.patient, prescriber="x", prescribed_on=TODAY() - dt.timedelta(days=91))
    with pytest.raises(Exception, match="RG06"):
        s.validate_prescription(rx)


def test_api_isolation(w):
    r = w.api.post("/api/v1/pharmacy/dispensations", {"entity_id": w.a.pk, "date": str(TODAY())}, format="json")
    assert r.status_code == 201 and r.json()["number"].startswith("DEL-")
    assert w.api_nobody.get("/api/v1/pharmacy/medicines").json()["total"] == 0
    assert w.api_b.get(f"/api/v1/pharmacy/medicines/{w.para.pk}").status_code == 404
