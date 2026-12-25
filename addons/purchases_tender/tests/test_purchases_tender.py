"""Add-on purchases_tender: RG01–RG05."""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.exceptions import ValidationError

from addons.purchases_tender import services as s
from modules.purchases.models import SupplierPrice
from omni.sector_testing import shop_world
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


@pytest.fixture
def w():
    w = shop_world()
    w.p = w.product(name="Ciment 50 kg")
    w.a = w.contact("Cimencam", kind="company")
    w.a.email = "ventes@cimencam.cm"
    w.a.save()
    w.b = w.contact("Dangote", kind="company")
    w.t = s.create(entity_id=w.entity.pk, actor=None, title="Ciment pour le marché")
    w.line = s.add_line(w.t, {"product": w.p.pk, "quantity": "200"})
    return w


def test_rg02_open_needs_two_suppliers_and_sends_email(w):
    s.invite(w.t, w.a.pk)
    with pytest.raises(ValidationError):
        s.open_tender(w.t, None)
    s.invite(w.t, w.b.pk)
    s.open_tender(w.t, None)
    assert len(mail.outbox) == 1 and "Ciment 50 kg : 200" in mail.outbox[0].body
    with pytest.raises(ValidationError):  # RG01
        s.add_line(w.t, {"label": "Sable"})


def test_rg03_rg04_rg05_compare_and_award(w):
    for sup in (w.a, w.b):
        s.invite(w.t, sup.pk)
    s.open_tender(w.t, None)
    with pytest.raises(ValidationError):  # RG03
        s.record_bid(w.t, {"supplier": w.a.pk})
    s.record_bid(w.t, {"supplier": w.a.pk, f"price_{w.line.pk}": "5200", "lead_days": "5"})
    with pytest.raises(ValidationError):  # RG04 only one bid
        s.award(w.t, w.t.bids.get(supplier=w.a).pk, None)
    s.record_bid(w.t, {"supplier": w.b.pk, f"price_{w.line.pk}": "4900"})
    d = s.detail(w.t)
    assert [b["best"] for b in d["bids"]] == [False, True] and d["lines"][0]["best"] == "4900.00"
    po = s.award(w.t, w.t.bids.get(supplier=w.b).pk, None)
    assert po.supplier_id == w.b.pk and po.total == Decimal("980000") and po.origin.startswith("purchases_tender:")
    assert SupplierPrice.objects.get(supplier=w.b, product=w.p).price == Decimal("4900")
    w.t.refresh_from_db()
    assert w.t.state == "awarded"


def test_api(w):
    root = get_user_model().objects.create_superuser("root_ao", "r@x.cm", "x")
    api = client(root)
    r = api.post(
        f"/api/v1/purchases_tender/tenders/{w.t.pk}/suppliers", {"supplier": w.a.pk}, content_type="application/json"
    )
    assert r.status_code == 200
    assert (
        api.post(f"/api/v1/purchases_tender/tenders/{w.t.pk}/open", {}, content_type="application/json").status_code
        == 422
    )
    assert api.get(f"/api/v1/purchases_tender/tenders/{w.t.pk}").json()["bids"][0]["supplier"] == "Cimencam"
    assert client(w.user).get(f"/api/v1/purchases_tender/tenders/{w.t.pk}").status_code in (403, 404)
