"""Module 85: title validity and cap, explosives register and blast reconciliation, weighbridge, royalties,
environmental exceedances."""
import datetime as dt
from decimal import Decimal as D

import pytest
from django.utils import timezone

from modules.mining import services as s
from modules.mining.models import Blast, EnvReading, Explosive, MagazineEntry, Material, Production, Site, Ticket, Title
from modules.mining.workflows import blast_flow
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world

NOW = timezone.now()
TODAY = timezone.localdate()


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("mining")
    w.title = Title.objects.create(entity=w.a, number="AEC-12", kind="quarry", holder=contact(w.a, "Carrière SA"),
                                   area_ha=D("5"), valid_from=TODAY - dt.timedelta(days=365),
                                   valid_to=TODAY + dt.timedelta(days=365), annual_cap_t=D("1000"))
    w.site = Site.objects.create(entity=w.a, code="NK", name="Nkometou", title=w.title)
    w.gravel = Material.objects.get(entity=w.a, code="G0515")
    Material.objects.filter(pk=w.gravel.pk).update(price=D("12000"), royalty_rate=D("2"))
    w.gravel.refresh_from_db()
    w.anfo = Explosive.objects.get(entity=w.a, code="ANFO")
    return w


def mag(w, kind, qty, blast=None):
    e = MagazineEntry(entity=w.a, explosive=w.anfo, at=NOW, kind=kind, quantity=D(qty), blast=blast,
                      blaster="Tireur 42" if blast else "")
    s.validate_magazine(e)
    e.save()
    return e


def test_contract_defaults(w):
    assert_contract("mining")
    assert_defaults_idempotent("mining", w.a)


def test_rg01_rg02_production(w):
    p = Production(entity=w.a, site=w.site, date=TODAY, material=w.gravel, quantity=D("900"))
    s.validate_production(p)
    p.save()
    with pytest.raises(Exception, match="RG02"):
        s.validate_production(Production(entity=w.a, site=w.site, date=TODAY, material=w.gravel, quantity=D("200")))
    with pytest.raises(Exception, match="RG01"):
        s.validate_production(Production(entity=w.a, site=w.site, date=TODAY + dt.timedelta(days=400),
                                         material=w.gravel, quantity=D("1")))


def test_rg03_to_rg05_explosives(w):
    mag(w, "receipt", "500")
    b = Blast.objects.create(entity=w.a, site=w.site, planned_at=NOW, holes=20, blaster="Tireur 42")
    with pytest.raises(Exception, match="RG04"):
        blast_flow.run(b, "fire", actor=w.manager)
    with pytest.raises(Exception, match="RG03"):
        mag(w, "issue", "600", b)
    mag(w, "issue", "300", b)
    blast_flow.run(Blast.objects.get(pk=b.pk), "fire", actor=w.manager)
    mag(w, "return", "40", b)
    with pytest.raises(Exception, match="RG03"):
        mag(w, "return", "300", b)
    assert s.magazine_stock(w.anfo) == D("240")
    with pytest.raises(Exception, match="RG05"):
        blast_flow.run(Blast.objects.get(pk=b.pk), "reconcile", actor=w.manager, data={"consumed": {"ANFO": "300"}})
    blast_flow.run(Blast.objects.get(pk=b.pk), "reconcile", actor=w.manager, data={"consumed": {"ANFO": "260"}})
    with pytest.raises(Exception, match="RG03"):
        s.validate_magazine(MagazineEntry.objects.first())                       # register is immutable


def test_rg06_rg07_rg08_weighbridge_and_royalties(w):
    cust = contact(w.a, "BTP Client")
    with pytest.raises(Exception, match="RG07"):
        s.validate_ticket(Ticket(entity=w.a, site=w.site, material=w.gravel, customer=cust, truck="LT 1", axles=3,
                                 gross_t=D("30"), tare_t=D("10")))
    t = Ticket(entity=w.a, site=w.site, material=w.gravel, customer=cust, truck="LT 1", axles=3, gross_t=D("25"),
               tare_t=D("10"))
    s.validate_ticket(t)
    t.save()
    assert t.net_t == D("15") and t.amount == D("180000") and t.royalty == D("3600") + D("2250")
    t = s.invoice_ticket(t, w.manager)
    assert t.invoice_number
    Production.objects.create(entity=w.a, site=w.site, date=TODAY, material=w.gravel, quantity=D("100"))
    r = s.royalties(entity_id=w.a.pk, year=NOW.year, month=NOW.month)
    assert r["royalty_total"] == D("5850") and r["rehabilitation_provision"] == D("2500")
    assert s.site_dashboard(w.site)["stockpile_t"] == D("85")


def test_rg10_environment(w):
    r = EnvReading(entity=w.a, site=w.site, at=NOW, parameter="dust", value=D("180"))
    s.validate_reading(r)
    assert r.exceeds


def test_api_isolation(w):
    assert w.api.get("/api/v1/mining/sites").json()["total"] == 1
    assert w.api_b.get(f"/api/v1/mining/sites/{w.site.pk}").status_code == 404
