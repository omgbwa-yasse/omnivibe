"""Module 61: mandate → listing → visits → offers → deal → commission invoice; rights and isolation."""
import datetime as dt
from decimal import Decimal

import pytest

from modules.real_estate_agency import services as s
from modules.real_estate_agency.models import AgentCommission, Lead, Listing, Mandate, Offer, Visit
from modules.real_estate_agency.workflows import deal_flow, mandate_flow, offer_flow
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world

from django.utils import timezone  # noqa: E402

TODAY = timezone.localdate()


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("real_estate_agency")
    w.owner = contact(w.a, "M. Fouda", kind="person")
    w.mandate = Mandate.objects.create(entity=w.a, owner=w.owner, start_date=TODAY - dt.timedelta(days=1),
                                       end_date=TODAY + dt.timedelta(days=90), asking_price=Decimal("50000000"),
                                       commission_rate=Decimal("5"), agent=w.manager)
    w.listing = Listing.objects.create(entity=w.a, mandate=w.mandate, title="Villa Bastos", city="Yaoundé",
                                       property_type="house", rooms=5, price=Decimal("50000000"), published=True)
    return w


def offer(w, amount, name):
    return Offer.objects.create(entity=w.a, listing=w.listing, buyer=contact(w.a, name, kind="person"),
                                amount=Decimal(amount))


def test_contract_defaults(w):
    assert_contract("real_estate_agency")
    assert_defaults_idempotent("real_estate_agency", w.a)


def test_rg02_visit_refused_before_activation(w):
    v = Visit(entity=w.a, listing=w.listing, visitor=w.owner, scheduled_at=dt.datetime.now())
    with pytest.raises(Exception, match="RG02"):
        s.validate_visit(v)


def test_full_sale_rg03_rg04_rg05_rg06(w):
    mandate_flow.run(w.mandate, "activate", actor=w.manager)
    o1, o2 = offer(w, "48000000", "Acheteur 1"), offer(w, "49000000", "Acheteur 2")
    offer_flow.run(o2, "accept", actor=w.manager)
    assert Offer.objects.get(pk=o1.pk).status == "refused"
    assert Mandate.objects.get(pk=w.mandate.pk).status == "under_offer"
    deal = o2.deal
    assert deal.commission == Decimal("2450000.00") and deal.number.startswith("VTE-")
    deal = deal_flow.run(deal, "close", actor=w.manager)
    assert deal.invoice.customer_id == w.owner.pk and deal.invoice.state == "posted"
    assert Mandate.objects.get(pk=w.mandate.pk).status == "completed"
    assert AgentCommission.objects.get(deal=deal).amount == Decimal("735000.00")


def test_rg03_commission_capped(w):
    w.mandate.commission_rate, w.mandate.commission_fixed = Decimal("9"), Decimal("1000000")
    assert s.commission_of(w.mandate, Decimal("10000000")) == Decimal("1000000.00")


def test_rg07_matching_and_rg08_expiry(w):
    mandate_flow.run(w.mandate, "activate", actor=w.manager)
    lead = Lead.objects.create(entity=w.a, contact=w.owner, city="yaoundé", budget_max=Decimal("60000000"),
                               rooms_min=4)
    assert [x["id"] for x in s.matching_listings(lead)["listings"]] == [w.listing.pk]
    Mandate.objects.filter(pk=w.mandate.pk).update(end_date=TODAY - dt.timedelta(days=1),
                                                   start_date=TODAY - dt.timedelta(days=30))
    assert s.expire_mandates(entity_id=w.a.pk) == 1


def test_api_rights_isolation(w):
    r = w.api.post("/api/v1/real_estate_agency/mandates", {
        "entity_id": w.a.pk, "owner_id": str(w.owner.pk), "start_date": str(TODAY),
        "end_date": str(TODAY + dt.timedelta(days=30)), "commission_rate": "50"}, format="json")
    assert r.status_code == 422                                                   # RG03
    assert w.api.post(f"/api/v1/real_estate_agency/mandates/{w.mandate.pk}/activate", {},
                      format="json").json()["status"] == "active"
    assert w.api_nobody.get("/api/v1/real_estate_agency/listings").json()["total"] == 0
    assert w.api_b.get(f"/api/v1/real_estate_agency/mandates/{w.mandate.pk}").status_code == 404
