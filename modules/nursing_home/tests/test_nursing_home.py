"""Module 107: room capacity, medication orders and records, monthly prorated billing, departure."""
import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.nursing_home import services as s
from modules.nursing_home.models import Administration, MedicationOrder, Resident, Room
from modules.nursing_home.workflows import resident_flow
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("nursing_home")
    w.family = contact(w.a, "Famille Abega", kind="person")
    w.room = Room.objects.create(entity=w.a, code="101", capacity=1, monthly_rate=Decimal("300000"))
    w.res = Resident.objects.create(entity=w.a, contact=contact(w.a, "Jeanne Abega", kind="person"), payer=w.family,
                                    room=w.room, birth_date=dt.date(1940, 3, 3), admitted_on=dt.date(2026, 11, 16),
                                    dependency=3, care_fee=Decimal("150000"))
    return w


def test_contract(w):
    assert_contract("nursing_home")
    assert_defaults_idempotent("nursing_home", w.a)


def test_rg01_room_full(w):
    with pytest.raises(Exception, match="RG01"):
        s.validate_resident(Resident(entity=w.a, contact=w.family, payer=w.family, room=w.room,
                                     birth_date=dt.date(1950, 1, 1), admitted_on=dt.date(2026, 12, 1)))


def test_rg05_monthly_prorated_once(w):
    b = s.bill_month(w.res, w.manager, {"month": "2026-11-01"})
    assert b.amount == Decimal("225000.00")          # 15 of 30 days of 450 000
    assert b.invoice.customer_id == w.family.pk
    with pytest.raises(Exception, match="RG05"):
        s.bill_month(w.res, w.manager, {"month": "2026-11-01"})
    assert s.bill_month(w.res, w.manager, {"month": "2026-12-01"}).amount == Decimal("450000.00")


def test_medication_rg03_rg04_and_round_sheet(w):
    o = MedicationOrder(entity=w.a, resident=w.res, medicine="Doliprane", dose="1 g", times="08:00,20:00",
                        start_on=timezone.localdate())
    s.validate_order(o)
    o.save()
    with pytest.raises(Exception, match="RG03"):
        s.validate_order(MedicationOrder(entity=w.a, resident=w.res, medicine="x", dose="x", times="25:00",
                                         start_on=timezone.localdate()))
    assert len(s.doses_due(entity_id=w.a.pk)) == 2
    at = timezone.make_aware(dt.datetime.combine(timezone.localdate(), dt.time(8, 0)))
    with pytest.raises(Exception, match="RG04"):
        s.validate_administration(Administration(entity=w.a, order=o, planned_at=at, outcome="refused"))
    a = Administration(entity=w.a, order=o, planned_at=at, outcome="given")
    s.validate_administration(a)
    a.save()
    assert [d["time"] for d in s.doses_due(entity_id=w.a.pk)] == ["20:00"]
    r = resident_flow.run(w.res, "leave", actor=w.manager, data={"reason": "Retour en famille"})
    assert r.left_on and MedicationOrder.objects.get(pk=o.pk).end_on == r.left_on


def test_api_isolation(w):
    assert w.api_nobody.get("/api/v1/nursing_home/residents").json()["total"] == 0
    assert w.api_b.get(f"/api/v1/nursing_home/residents/{w.res.pk}").status_code == 404
