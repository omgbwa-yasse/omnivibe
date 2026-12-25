"""Module 82: area and rotation, inputs from stock, organic rule, pre-harvest interval, lots, margin."""
import datetime as dt
from decimal import Decimal as D

import pytest
from django.utils import timezone

from modules.farming import services as s
from modules.farming.models import Crop, CropCycle, Operation, OperationType, Plot, Season
from modules.farming.workflows import cycle_flow
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, product, stock_in, world

TODAY = timezone.localdate()


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("farming")
    w.plot = Plot.objects.create(entity=w.a, code="P1", name="Bas-fond", area_ha=D("2"))
    w.s1 = Season.objects.create(entity=w.a, code="2026A", name="Saison 1", start=TODAY - dt.timedelta(days=200),
                                 end=TODAY - dt.timedelta(days=100))
    w.s2 = Season.objects.create(entity=w.a, code="2026B", name="Saison 2", start=TODAY - dt.timedelta(days=60),
                                 end=TODAY + dt.timedelta(days=60))
    w.npk = product(w.a, "NPK 20-10-10", price="20000", cost="15000")
    stock_in(w.a, w.npk, 10)
    return w


def cycle(w, crop="tomato", season=None, area="1.5"):
    c = CropCycle(entity=w.a, plot=w.plot, season=season or w.s2, crop=Crop.objects.get(entity=w.a, code=crop),
                  area_ha=D(area), expected_yield=D("20000"))
    s.validate_cycle(c)
    c.save()
    return c


def test_contract_defaults(w):
    assert_contract("farming")
    assert_defaults_idempotent("farming", w.a)


def test_rg01_rg02_area_and_rotation(w):
    cycle(w, "potato", season=w.s1, area="2")
    with pytest.raises(Exception, match="RG02"):
        cycle(w, "tomato")                                   # Solanaceae after Solanaceae
    cycle(w, "beans", area="1.5")
    with pytest.raises(Exception, match="RG01"):
        cycle(w, "maize", area="1")


def test_f03_f04_inputs_harvest_and_margin(w):
    c = cycle_flow.run(cycle(w), "sow", actor=w.manager)
    op = Operation.objects.create(entity=w.a, cycle=c, type=OperationType.objects.get(entity=w.a, code="spraying"),
                                  date=TODAY - dt.timedelta(days=5), labour_cost=D("10000"))
    s.add_input(op, w.manager, {"product_id": w.npk.pk, "quantity": "4", "unit_cost": "15000",
                                "preharvest_days": 14})
    from modules.stock.services import available
    assert available(w.npk) == 6
    with pytest.raises(Exception, match="RG06"):
        s.harvest(c, w.manager, {"date": TODAY.isoformat(), "quantity": "100"})
    lot = s.harvest(c, w.manager, {"date": (TODAY + dt.timedelta(days=10)).isoformat(), "quantity": "30000"})
    assert lot.number.startswith("LOT-")
    buyer = contact(w.a, "Grossiste")
    s.sell_lot(lot, w.manager, {"buyer_id": buyer.pk, "quantity": "20000", "unit_price": "150"})
    with pytest.raises(Exception, match="RG08"):
        s.sell_lot(lot, w.manager, {"buyer_id": buyer.pk, "quantity": "20000", "unit_price": "150"})
    m = s.cycle_margin(CropCycle.objects.get(pk=c.pk))
    assert m["cost"] == D("70000") and m["revenue"] == D("3000000") and m["yield_per_ha"] == D("20000.00")
    t = s.traceability(lot)
    assert t["operations"][0]["inputs"][0]["preharvest_days"] == 14 and t["buyers"][0]["invoice"]


def test_rg04_organic(w):
    Plot.objects.filter(pk=w.plot.pk).update(organic=True)
    c = cycle_flow.run(cycle(w, "maize"), "sow", actor=w.manager)
    op = Operation.objects.create(entity=w.a, cycle=c, type=OperationType.objects.get(entity=w.a, code="fertilising"),
                                  date=TODAY)
    with pytest.raises(Exception, match="RG04"):
        s.add_input(op, w.manager, {"product_id": w.npk.pk, "quantity": "1", "organic_allowed": False})


def test_api_isolation(w):
    assert w.api.get("/api/v1/farming/plots").json()["total"] == 1
    assert w.api_b.get(f"/api/v1/farming/plots/{w.plot.pk}").status_code == 404
