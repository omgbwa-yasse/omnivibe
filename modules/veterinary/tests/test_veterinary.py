"""Module 52: microchip, consultation closing, stock issue, billing to owner, boosters, isolation."""
import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.stock.services import available
from modules.veterinary import services as s
from modules.veterinary.models import Animal, Vaccination, Visit, VisitLine
from modules.veterinary.workflows import visit_flow
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, product, stock_in, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("veterinary")
    w.owner = contact(w.a, "Ferme Nkolo", kind="organization")
    w.dog = Animal.objects.create(entity=w.a, owner=w.owner, name="Rex", species="dog")
    w.drug = product(w.a, "Ivermectine", price="1500")
    stock_in(w.a, w.drug, 10)
    w.visit = Visit.objects.create(entity=w.a, number="VET-T-1", animal=w.dog, date=timezone.localdate(),
                                   reason="Boiterie")
    return w


def test_contract(w):
    assert_contract("veterinary")
    assert_defaults_idempotent("veterinary", w.a)


def test_rg01_microchip(w):
    with pytest.raises(Exception, match="RG01"):
        s.validate_animal(Animal(entity=w.a, owner=w.owner, name="x", species="cat", microchip="12345"))
    s.validate_animal(Animal(entity=w.a, owner=w.owner, name="x", species="cat", microchip="250269604000001"))


def test_close_rg03_rg05(w):
    with pytest.raises(Exception, match="RG03"):
        visit_flow.run(w.visit, "close", actor=w.manager)
    line = VisitLine(entity=w.a, visit=w.visit, product=w.drug, description="Ivermectine", quantity=2)
    s.validate_line(line)
    line.save()
    Visit.objects.filter(pk=w.visit.pk).update(diagnosis="Entorse", weight=Decimal("24.5"))
    v = visit_flow.run(w.visit, "close", actor=w.manager)
    assert available(w.drug) == Decimal("8") and v.total == Decimal("3000.00")
    assert v.invoice.customer_id == w.owner.pk and Animal.objects.get(pk=w.dog.pk).weight == Decimal("24.5")
    with pytest.raises(Exception, match="RG02"):
        s.validate_line(VisitLine(entity=w.a, visit=v, description="x"))


def test_rg04_booster_and_rg06(w):
    vac = Vaccination(entity=w.a, animal=w.dog, vaccine="Rage", date=dt.date(2026, 1, 15))
    s.validate_vaccination(vac)
    vac.save()
    assert vac.next_due == dt.date(2027, 1, 15)
    Animal.objects.filter(pk=w.dog.pk).update(deceased_on=dt.date(2026, 12, 1))
    with pytest.raises(Exception, match="RG06"):
        s.validate_visit(Visit(entity=w.a, animal=Animal.objects.get(pk=w.dog.pk), date=timezone.localdate()))


def test_api_isolation(w):
    assert w.api_nobody.get("/api/v1/veterinary/animals").json()["total"] == 0
    assert w.api_b.get(f"/api/v1/veterinary/animals/{w.dog.pk}").status_code == 404
