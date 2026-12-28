import datetime as dt

import pytest
from django.utils import timezone

from addons.website_restaurant import services as s
from addons.website_restaurant.models import FoodOrder, TableBooking
from modules.restaurant.models import MenuItem
from modules.website.testing import online_site, post
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def _item(w, name, price, course="main"):
    from modules.products.models import Product, UnitOfMeasure

    unit = UnitOfMeasure.objects.filter(entity=w.a).first() or UnitOfMeasure.objects.create(
        entity=w.a, code="u", name="Portion"
    )
    p = Product.objects.create(
        entity=w.a, code=name[:6].upper(), name=name, unit=unit, sale_price=price, currency="XAF", kind="service"
    )
    return MenuItem.objects.create(entity=w.a, product=p, course=course)


def test_menu_order_to_kitchen_and_booking():
    w = world("website", extra=("restaurant.operate", "restaurant.manage", "website_restaurant.operate"))
    ndole = _item(w, "Ndolè", 3500)
    _item(w, "Jus de bissap", 500, "drink")
    site, c = online_site(
        w.a,
        [{"type": "food_menu", "data": {"title": "Carte", "ordering": True}}, {"type": "table_booking", "data": {}}],
    )
    html = c.get(f"/api/v1/s/{site.slug}/").content.decode()
    assert "Ndolè" in html and "Boissons" in html
    r = post(c, site, "food_order", {f"q_{ndole.pk}": "2", "name": "Awa", "phone": "690000000", "mode": "pickup"})
    assert r.status_code == 200 and "CMD-" in r.content.decode()
    o = FoodOrder.objects.get(site=site)
    assert str(o.total) == "7000.00"
    s.accept(o, actor=w.manager)
    o.refresh_from_db()
    assert o.state == "accepted" and o.restaurant_order.lines.count() == 1
    soon = (timezone.localtime() + dt.timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M")
    r = post(c, site, "table_booking", {"name": "Bob", "phone": "1", "start": soon, "covers": "4"})
    assert r.status_code == 422  # P03: 60 minutes notice
    later = (timezone.localtime() + dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
    r = post(c, site, "table_booking", {"name": "Bob", "phone": "1", "start": later, "covers": "40"})
    assert r.status_code == 422  # P02: 12 covers
    r = post(c, site, "table_booking", {"name": "Bob", "phone": "1", "start": later, "covers": "4"})
    assert r.status_code == 200 and TableBooking.objects.get(site=site).covers == 4
