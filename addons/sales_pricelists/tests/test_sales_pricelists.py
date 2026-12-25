"""Add-on sales_pricelists: RG01–RG05."""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from addons.sales_pricelists import services as s
from addons.sales_pricelists.models import Item, PriceList
from modules.sales import services as sales
from omni.sector_testing import shop_world
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


@pytest.fixture
def w():
    w = shop_world()
    w.p = w.product()
    w.p.sale_price = Decimal("1000")
    w.p.save(update_fields=["sale_price"])
    w.vip = w.contact()
    w.std = PriceList.objects.create(entity=w.entity, name="Public", is_default=True)
    Item.objects.create(pricelist=w.std, product=None, min_quantity=10, discount_percent=Decimal("5"))
    w.gros = PriceList.objects.create(entity=w.entity, name="Grossistes")
    Item.objects.create(pricelist=w.gros, product=w.p, min_quantity=1, price=Decimal("900"))
    Item.objects.create(pricelist=w.gros, product=w.p, min_quantity=100, price=Decimal("800"))
    s.assign(w.gros, [w.vip.pk])
    return w


def line(w, customer, qty, **extra):
    doc = sales.create_document(entity=w.entity, customer=customer, lines=[{"product": w.p, "quantity": qty, **extra}])
    return doc.lines.get()


def test_rg01_rg02_customer_list_and_volume(w):
    assert line(w, w.vip, 5).unit_price == Decimal("900")
    assert line(w, w.vip, 150).unit_price == Decimal("800")
    other = line(w, w.contact(), 12)  # default list, all-articles 5 % from 10 units
    assert other.unit_price == Decimal("1000") and other.discount_percent == Decimal("5")
    assert line(w, None, 2).discount_percent == 0


def test_rg03_hand_price_kept(w):
    assert line(w, w.vip, 5, unit_price=Decimal("950")).unit_price == Decimal("950")


def test_rg04_expired_list_ignored(w):
    import datetime as dt

    w.gros.valid_to = dt.date(2000, 1, 1)
    w.gros.save()
    assert line(w, w.vip, 5).unit_price == Decimal("1000")


def test_api(w):
    root = get_user_model().objects.create_superuser("root_pl", "r@x.cm", "x")
    api = client(root)
    r = api.get(
        f"/api/v1/sales_pricelists/price?entity={w.entity.pk}&product={w.p.pk}&customer={w.vip.pk}&quantity=100"
    )
    assert r.status_code == 200 and r.json()["net"] == "800.00"
    r = api.post(
        f"/api/v1/sales_pricelists/lists/{w.std.pk}/items", {"min_quantity": "5"}, content_type="application/json"
    )
    assert r.status_code == 422
    assert client(w.user).get(f"/api/v1/sales_pricelists/lists?entity={w.entity.pk}").status_code in (200, 403)
