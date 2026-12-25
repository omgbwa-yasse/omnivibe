"""Portals: feed of the published listings (XML and JSON), contact requests become leads, once, rights."""
from __future__ import annotations

import datetime as dt
import json
import xml.etree.ElementTree as ET
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.test import Client
from django.utils import timezone

from addons.real_estate_portals import services as s
from addons.real_estate_portals.models import Portal, PortalLead
from modules.real_estate_agency.models import Lead, Listing, Mandate
from omni.testing import contact
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db
TODAY = timezone.localdate()


@pytest.fixture
def w(db):
    w = world("real_estate_agency")
    owner = contact(w.a, "M. Fouda", kind="person")

    def listing(title, kind="sale", status="active", published=True, number="M-1"):
        m = Mandate.objects.create(entity=w.a, owner=owner, kind=kind, start_date=TODAY,
                                   end_date=TODAY + dt.timedelta(days=90), asking_price=Decimal("50000000"))
        Mandate.objects.filter(pk=m.pk).update(status=status, number=number)
        return Listing.objects.create(entity=w.a, mandate_id=m.pk, title=title, city="Yaoundé", district="Bastos",
                                      property_type="house", rooms=5, surface=Decimal("320"),
                                      price=Decimal("50000000"), published=published)
    w.villa = listing("Villa Bastos")
    listing("Studio Essos", kind="rental", number="M-2")
    listing("Brouillon", published=False, number="M-3")
    listing("Mandat expiré", status="expired", number="M-4")
    w.portal = Portal.objects.create(entity_id=w.a.pk, name="Trovit")
    return w


def test_feed_lists_only_published_active_listings(w):
    _, body, ctype = s.feed(w.portal.token)
    root = ET.fromstring(body.split("\n", 1)[1])
    assert ctype == "application/xml" and [a.findtext("title") for a in root] == ["Studio Essos", "Villa Bastos"]
    villa = root[1]
    assert villa.findtext("type") == "For Sale" and villa.find("price").get("currency")
    assert villa.findtext("city_area") == "Bastos" and villa.find("floor_area").get("unit") == "meters"
    w.portal.refresh_from_db()
    w.portal.format, w.portal.kinds = "json", "rental"
    w.portal.save()
    ads = json.loads(s.feed(w.portal.token)[1])["ads"]
    assert [a["id"] for a in ads] == ["M-2"]
    assert Portal.objects.get(pk=w.portal.pk).pulls == 2
    with pytest.raises(ValidationError):
        s.feed("nope")


def test_contact_request_becomes_a_lead_once(w):
    c = Client()
    url = f"/api/v1/real_estate_portals/leads/{w.portal.token}"
    body = {"external_id": "T-9", "reference": "M-1", "name": "Alice Mbarga", "phone": "+237 699 11 22 33",
            "message": "Visite possible samedi ?"}
    r = c.post(url, json.dumps(body), content_type="application/json")
    assert r.status_code == 200
    lead = Lead.objects.get(pk=r.json()["lead"])
    assert lead.kind == "sale" and lead.city == "Yaoundé" and lead.property_type == "house" and \
        "samedi" in lead.notes and lead.contact.name == "Alice Mbarga"
    assert c.post(url, json.dumps(body), content_type="application/json").json()["lead"] == lead.pk
    r = c.post(url, json.dumps({**body, "external_id": "T-10"}), content_type="application/json")
    assert Lead.objects.get(pk=r.json()["lead"]).contact_id == lead.contact_id      # same phone, same contact
    assert c.post(url, json.dumps({"name": "X"}), content_type="application/json").status_code == 400
    assert c.post("/api/v1/real_estate_portals/leads/nope", "{}", content_type="application/json").status_code \
        == 404


def test_screen_simulation_and_rights(w):
    x = s.simulate(w.manager, w.a.pk, w.portal.pk)
    assert x.lead_id and PortalLead.objects.count() == 1
    ov = s.overview(w.manager, w.a.pk)
    assert ov["portals"][0]["listings"] == 2 and ov["published"] == 2 and ov["leads"][0]["name"].startswith(
        "Prospect")
    with pytest.raises(Exception):  # noqa: B017 - omni PermissionDenied
        s.save(w.outsider, w.a.pk, {"name": "SeLoger"})
