"""Module 71: MARC access points, Koha/PMB import and export round trip, OPAC, circulation rules."""
import datetime as dt
from decimal import Decimal as D

import pytest
from django.test import Client
from django.utils import timezone

from modules.library import marc, services as s
from modules.library.models import Fine, Hold, Item, Patron, PatronCategory, Record
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world

TODAY = timezone.localdate()
KOHA = """<collection xmlns="http://www.loc.gov/MARC21/slim"><record><leader>00000nam a2200000 a 4500</leader>
<controlfield tag="001">K42</controlfield>
<datafield tag="020" ind1=" " ind2=" "><subfield code="a">978-2-07-036024-5</subfield></datafield>
<datafield tag="100" ind1="1" ind2=" "><subfield code="a">Beti, Mongo,</subfield></datafield>
<datafield tag="245" ind1="1" ind2="0"><subfield code="a">Ville cruelle /</subfield></datafield>
<datafield tag="260" ind1=" " ind2=" "><subfield code="b">Présence africaine</subfield><subfield code="c">1954</subfield></datafield>
<datafield tag="650" ind1=" " ind2="0"><subfield code="a">Cameroun</subfield></datafield>
<datafield tag="952" ind1=" " ind2=" "><subfield code="p">B0001</subfield><subfield code="o">843 BET</subfield><subfield code="y">BOOK</subfield></datafield>
<datafield tag="952" ind1=" " ind2=" "><subfield code="p">B0002</subfield><subfield code="o">843 BET</subfield><subfield code="y">BOOK</subfield></datafield>
</record></collection>"""
PMB = """<collection><record><leader>00000nam0 22</leader>
<datafield tag="010" ind1=" " ind2=" "><subfield code="a">2-7087-0123-4</subfield></datafield>
<datafield tag="200" ind1="1" ind2=" "><subfield code="a">L'Aventure ambiguë</subfield></datafield>
<datafield tag="700" ind1=" " ind2="1"><subfield code="a">Kane</subfield><subfield code="b">Cheikh Hamidou</subfield></datafield>
<datafield tag="210" ind1=" " ind2=" "><subfield code="c">Julliard</subfield><subfield code="d">1961</subfield></datafield>
<datafield tag="995" ind1=" " ind2=" "><subfield code="f">P0001</subfield><subfield code="k">843 KAN</subfield></datafield>
</record></collection>"""


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("library")
    s.import_marcxml(entity_id=w.a.pk, data=KOHA, fmt="marc21", actor=w.manager)
    w.rec = Record.objects.get(entity=w.a, isbn="9782070360245")
    w.i1, w.i2 = Item.objects.filter(record=w.rec).order_by("barcode")
    adult = PatronCategory.objects.get(entity=w.a, code="ADULT")
    w.p = Patron.objects.create(entity=w.a, contact=contact(w.a, "Lecteur"), card_number="C1", category=adult,
                                expires_on=TODAY + dt.timedelta(days=300))
    w.p2 = Patron.objects.create(entity=w.a, contact=contact(w.a, "Lecteur 2"), card_number="C2", category=adult,
                                 expires_on=TODAY + dt.timedelta(days=300))
    return w


def test_contract_defaults(w):
    assert_contract("library")
    assert_defaults_idempotent("library", w.a)


def test_f02_marc_access_points_and_import(w):
    assert (w.rec.title, w.rec.author, w.rec.year, w.rec.publisher) == ("Ville cruelle", "Beti, Mongo",
                                                                         "1954", "Présence africaine")
    assert w.i1.call_number == "843 BET" and w.i1.item_type.code == "BOOK"
    again = s.import_marcxml(entity_id=w.a.pk, data=KOHA, fmt="marc21", actor=w.manager)
    assert again["duplicates"] == 1 and again["created"] == 0                     # RG02
    dry = s.import_marcxml(entity_id=w.a.pk, data=PMB, fmt="unimarc", actor=w.manager, dry_run=True)
    assert dry["created"] == 1 and not Record.objects.filter(isbn="2708701234").exists()
    s.import_marcxml(entity_id=w.a.pk, data=PMB, fmt="unimarc", actor=w.manager)
    r = Record.objects.get(isbn="2708701234")
    assert r.author == "Kane Cheikh Hamidou" and r.items.get().barcode == "P0001"


def test_f03_export_round_trip(w):
    xml = s.export_marcxml(entity_id=w.a.pk)
    recs = marc.parse_marcxml(xml)
    assert marc.access_points("marc21", recs[0])["title"] == "Ville cruelle"
    assert len([f for f in recs[0]["fields"] if f["tag"] == "952"]) == 2


def test_f04_opac_public(w):
    r = Client().get(f"/api/v1/library/opac/{w.a.pk}", {"q": "beti cruelle"})
    assert r.status_code == 200 and r.json()["results"][0]["available"] == 2


def test_rg03_rg06_rg07_rg08_circulation(w):
    loan = s.checkout(item=w.i1, patron=w.p, actor=w.manager, on=TODAY - dt.timedelta(days=30))
    s.checkout(item=w.i2, patron=w.p, actor=w.manager)
    h = Hold(entity=w.a, record=w.rec, patron=w.p2)
    s.validate_hold(h)
    h.save()
    with pytest.raises(Exception, match="RG08"):
        s.renew(Loan_from(loan), w.manager)
    out = s.checkin(item=w.i1, actor=w.manager)
    assert out["fine"] == D("900") and out["hold_for"] == w.p2.pk                 # 9 days × 100
    with pytest.raises(Exception, match="RG05"):
        s.checkout(item=w.i1, patron=w.p, actor=w.manager)
    s.checkout(item=Item.objects.get(pk=w.i1.pk), patron=w.p2, actor=w.manager)
    Fine.objects.create(entity=w.a, patron=w.p, reason="damage", amount=D("5000"))
    s.checkin(item=w.i2, actor=w.manager)
    with pytest.raises(Exception, match="RG03"):
        s.checkout(item=Item.objects.get(pk=w.i2.pk), patron=w.p, actor=w.manager)


def Loan_from(loan):
    from modules.library.models import Loan
    return Loan.objects.get(pk=loan.pk)


def test_rg09_rg10_holds_and_lost(w):
    with pytest.raises(Exception, match="RG09"):                                  # copies on shelf
        s.validate_hold(Hold(entity=w.a, record=w.rec, patron=w.p))
    s.checkout(item=w.i1, patron=w.p, actor=w.manager)
    s.declare_lost(Item.objects.get(pk=w.i1.pk), w.manager, {})
    assert s.fines_due(w.p) == D("10000")
    assert s.overdue(entity_id=w.a.pk) == []


def test_api_isolation(w):
    assert w.api.get("/api/v1/library/records").json()["total"] == 1
    assert w.api_b.get(f"/api/v1/library/records/{w.rec.pk}").status_code == 404
    assert Client().get(f"/api/v1/library/opac/{w.b.pk}").json()["results"] == []
