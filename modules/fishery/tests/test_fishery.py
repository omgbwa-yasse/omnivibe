"""Module 84: stocking density, sampling, feed ration, water alerts, licence, closed season, quota, first sale."""
import datetime as dt
from decimal import Decimal as D

import pytest
from django.utils import timezone

from modules.fishery import services as s
from modules.fishery.models import (Catch, ClosedSeason, FishSpecies, Licence, Quota, Stocking, Trip, Unit, Vessel,
                                    WaterReading)
from modules.fishery.workflows import trip_flow
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, product, stock_in, world

NOW = timezone.now()
TODAY = timezone.localdate()


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("fishery")
    w.tlp = FishSpecies.objects.get(entity=w.a, code="TLP")
    w.boa = FishSpecies.objects.get(entity=w.a, code="BOA")
    w.pond = Unit.objects.create(entity=w.a, code="B1", volume_m3=D("500"), max_density_kg_m3=D("10"))
    w.v = Vessel.objects.create(entity=w.a, name="Espoir", registration="KR-12", length_m=D("12"),
                                owner=contact(w.a, "Armateur"))
    Licence.objects.create(entity=w.a, vessel=w.v, number="L1", valid_from=TODAY - dt.timedelta(days=10),
                           valid_to=TODAY + dt.timedelta(days=300), gear="filet maillant", zone="côtière")
    return w


def stocking(w, count=10000, g="5"):
    st = Stocking(entity=w.a, code="T1", unit=w.pond, species=w.tlp, stocked_on=TODAY, initial_count=count,
                  initial_avg_g=D(g), fingerling_cost=D("500000"))
    s.validate_stocking(st)
    st.save()
    return st


def test_contract_defaults(w):
    assert_contract("fishery")
    assert_defaults_idempotent("fishery", w.a)


def test_rg01_rg03_aquaculture(w):
    with pytest.raises(Exception, match="RG01"):
        stocking(w, count=10000, g="600")                            # 6 t > 5 t capacity
    st = stocking(w)
    feed = product(w.a, "Granulé 3 mm", cost="700")
    stock_in(w.a, feed, 1000)
    s.sample(st, w.manager, {"fish_weighed": 50, "total_g": "10000", "dead": 500})
    st.refresh_from_db()
    assert st.count == 9500 and s.biomass_kg(st) == D("1900.000")
    with pytest.raises(Exception, match="RG03"):
        s.feed(st, w.manager, {"product_id": feed.pk, "quantity_kg": "200"})
    s.feed(st, w.manager, {"product_id": feed.pk, "quantity_kg": "90", "unit_cost": "700"})
    st = s.harvest(st, w.manager, {"weight_kg": "1900", "count": 9500})
    assert st.status == "harvested"


def test_rg04_water_alerts(w):
    r = WaterReading(entity=w.a, unit=w.pond, at=NOW, oxygen_mg_l=D("2.5"), ph=D("7"))
    s.validate_reading(r)
    assert r.alerts == ["oxygen"]


def test_rg05_to_rg09_capture(w):
    with pytest.raises(Exception, match="RG05"):
        s.validate_trip(Trip(entity=w.a, vessel=w.v, departed_at=NOW, zone="hauturière", gear="chalut"))
    t = Trip(entity=w.a, vessel=w.v, departed_at=NOW, zone="côtière", gear="filet maillant")
    s.validate_trip(t)
    t.save()
    with pytest.raises(Exception, match="RG08"):
        trip_flow.run(t, "land", actor=w.manager)
    ClosedSeason.objects.create(entity=w.a, species=w.boa, start=TODAY - dt.timedelta(days=1), end=TODAY + dt.timedelta(days=1))
    with pytest.raises(Exception, match="RG06"):
        s.validate_catch(Catch(entity=w.a, trip=t, species=w.boa, weight_kg=D("100")))
    Quota.objects.create(entity=w.a, vessel=w.v, species=w.tlp, year=TODAY.year, tonnes=D("1"))
    c = Catch(entity=w.a, trip=t, species=w.tlp, weight_kg=D("800"))
    s.validate_catch(c)
    c.save()
    with pytest.raises(Exception, match="RG07"):
        s.validate_catch(Catch(entity=w.a, trip=t, species=w.tlp, weight_kg=D("300")))
    with pytest.raises(Exception, match="RG09"):
        s.first_sale(c, w.manager, {"buyer_id": contact(w.a, "Mareyeuse").pk, "weight_kg": "100", "price_kg": "1500"})
    trip_flow.run(t, "land", actor=w.manager)
    fs = s.first_sale(c, w.manager, {"buyer_id": contact(w.a, "Mareyeuse").pk, "weight_kg": "500", "price_kg": "1500"})
    assert fs.invoice_number
    row = s.landings(entity_id=w.a.pk, year=TODAY.year)[0]
    assert row["kg"] == D("800") and row["value"] == D("750000")


def test_api_isolation(w):
    assert w.api.get("/api/v1/fishery/vessels").json()["total"] == 1
    assert w.api_b.get(f"/api/v1/fishery/vessels/{w.v.pk}").status_code == 404
