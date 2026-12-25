"""Module 83: parents, breeding and birth, withdrawal period, batch feed / mortality / sale and FCR."""
import datetime as dt
from decimal import Decimal as D

import pytest
from django.utils import timezone

from modules.livestock import services as s
from modules.livestock.models import Animal, Batch, Breeding, Species, Treatment, Weighing
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, product, stock_in, world

TODAY = timezone.localdate()


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("livestock")
    w.cattle = Species.objects.get(entity=w.a, code="cattle")
    w.cow = Animal.objects.create(entity=w.a, tag="CM-001", species=w.cattle, sex="F", born_on=TODAY - dt.timedelta(days=1200))
    w.bull = Animal.objects.create(entity=w.a, tag="CM-002", species=w.cattle, sex="M", born_on=TODAY - dt.timedelta(days=1500))
    w.buyer = contact(w.a, "Boucherie")
    return w


def test_contract_defaults(w):
    assert_contract("livestock")
    assert_defaults_idempotent("livestock", w.a)


def test_rg01_rg03_f04_breeding_and_birth(w):
    with pytest.raises(Exception, match="RG01"):
        s.validate_animal(Animal(entity=w.a, tag="X", species=w.cattle, sex="F", mother=w.bull))
    b = Breeding(entity=w.a, female=w.cow, male=w.bull, served_on=TODAY - dt.timedelta(days=280))
    s.validate_breeding(b)
    b.save()
    assert b.expected_on == TODAY + dt.timedelta(days=3)
    assert s.calvings_due(entity_id=w.a.pk)[0]["female"] == "CM-001"
    with pytest.raises(Exception, match="RG03"):
        s.validate_breeding(Breeding(entity=w.a, female=w.cow, served_on=TODAY))
    calf = s.record_birth(b, w.manager, {"date": TODAY.isoformat(), "young": [["CM-003", "M"]]})[0]
    assert calf.mother_id == w.cow.pk and Breeding.objects.get(pk=b.pk).status == "born"


def test_rg06_withdrawal_blocks_sale(w):
    t = Treatment(entity=w.a, animal=w.cow, date=TODAY - dt.timedelta(days=10), kind="cure", product_name="Oxytétracycline")
    s.validate_treatment(t)
    t.save()
    assert t.meat_withdrawal_days == 28
    with pytest.raises(Exception, match="RG06"):
        s.sell(entity_id=w.a.pk, actor=w.manager, data={"animal_id": w.cow.pk, "buyer_id": w.buyer.pk, "amount": "450000"})
    later = (TODAY + dt.timedelta(days=19)).isoformat()
    sale = s.sell(entity_id=w.a.pk, actor=w.manager, data={"animal_id": w.cow.pk, "buyer_id": w.buyer.pk,
                                                           "amount": "450000", "date": later})
    assert sale.invoice_number and Animal.objects.get(pk=w.cow.pk).status == "slaughtered"


def test_rg05_rg07_batch_cycle_and_fcr(w):
    feed = product(w.a, "Aliment croissance", cost="400")
    stock_in(w.a, feed, 5000)
    b = Batch(entity=w.a, code="B1", species=Species.objects.get(entity=w.a, code="broiler"),
              placed_on=TODAY - dt.timedelta(days=42), initial_count=1000, chick_cost=D("500000"))
    s.validate_batch(b)
    b.save()
    s.feed(b, w.manager, {"product_id": feed.pk, "quantity_kg": "4000", "unit_cost": "400"})
    with pytest.raises(Exception, match="RG05"):
        s.record_mortality(b, w.manager, {"count": 2000})
    s.record_mortality(b, w.manager, {"count": 50})
    Weighing.objects.create(entity=w.a, batch=b, date=TODAY, weight_kg=D("2.2"))
    s.sell(entity_id=w.a.pk, actor=w.manager, data={"batch_id": b.pk, "buyer_id": w.buyer.pk, "count": 950,
                                                    "weight_kg": "2090", "amount": "2850000"})
    b.refresh_from_db()
    assert b.status == "closed"
    perf = s.batch_performance(b)
    assert perf["mortality_pct"] == 5 and perf["fcr"] == D("1.91") and perf["margin"] == D("750000")


def test_api_isolation(w):
    assert w.api.get("/api/v1/livestock/animals").json()["total"] == 2
    assert w.api_b.get(f"/api/v1/livestock/animals/{w.cow.pk}").status_code == 404
