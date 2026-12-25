"""Add-on stock_barcode: RG01–RG04."""
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from addons.stock_barcode import services as s
from modules.stock import services as stock
from modules.stock.models import StockMove
from omni.sector_testing import shop_world, stock_in
from omni.testing import UserFactory
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


@pytest.fixture
def w():
    w = shop_world()
    w.root = UserFactory(is_superuser=True)
    return w


def test_rg01_check_digit():
    assert s.check_digit("400638133393") == "1" and s.is_ean13("4006381333931")
    assert not s.is_ean13("4006381333932") and not s.is_ean13("12345")


def test_rg02_internal_codes_only_for_stocked_products_without_one(w):
    a, b = w.product("Ciment"), w.product("Tôle")
    w.product("Pose", kind="service")
    b.barcode = "4006381333931"
    b.save()
    out = s.assign_codes(actor=w.root, entity=w.entity)
    assert [x["name"] for x in out] == ["Ciment"]
    a.refresh_from_db()
    assert a.barcode.startswith("200") and s.is_ean13(a.barcode)
    assert s.assign_codes(actor=w.root, entity=w.entity) == []                 # nothing left


def test_rg03_rg04_scan_receipt_issue_count(w):
    p = w.product("Ciment")
    stock_in(w, p, 10, cost=100)
    code = s.assign_codes(actor=w.root, entity=w.entity)[0]["barcode"]
    assert s.lookup(actor=w.root, entity=w.entity, code=code)["product"]["name"] == "Ciment"
    assert s.lookup(actor=w.root, entity=w.entity, code=p.code)["product"]["id"] == str(p.pk)   # by product code
    s.scan(actor=w.root, entity=w.entity, code=code, kind="issue", quantity="3")
    s.scan(actor=w.root, entity=w.entity, code=code, kind="receipt", quantity="5")
    assert stock.available(p) == Decimal(12)
    with pytest.raises(ValidationError):
        s.scan(actor=w.root, entity=w.entity, code=code, kind="issue", quantity="99")      # no negative stock
    r = s.scan(actor=w.root, entity=w.entity, code=code, kind="count", quantity="7")
    assert r["available"] == "7" and StockMove.objects.filter(reference="scan").count() == 2
    with pytest.raises(ValidationError):
        s.scan(actor=w.root, entity=w.entity, code="000", kind="issue", quantity="1")


def test_api_and_labels(w):
    w.product("Ciment")
    api = client(w.root)
    r = api.post("/api/v1/stock_barcode/assign", {"entity": w.entity.pk}, format="json")
    code = r.json()["assigned"][0]["barcode"]
    assert api.get(f"/api/v1/stock_barcode/lookup?entity={w.entity.pk}&code={code}").status_code == 200
    assert api.get(f"/api/v1/stock_barcode/lookup?entity={w.entity.pk}&code=nope").status_code == 422
    items = api.get(f"/api/v1/stock_barcode/labels?entity={w.entity.pk}").json()["items"]
    assert items[0]["ean13"] and items[0]["barcode"] == code
    assert client(UserFactory()).get(f"/api/v1/stock_barcode/labels?entity={w.entity.pk}").status_code == 403
