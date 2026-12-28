import pytest

from addons.website_shop import services as s
from addons.website_shop.models import ShopListing, WebOrder
from modules.website.testing import online_site, post
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_cart_checkout_confirm_invoice():
    w = world("website", extra=("website_shop.operate",))
    from modules.products.models import Product, UnitOfMeasure

    unit = UnitOfMeasure.objects.filter(entity=w.a).first() or UnitOfMeasure.objects.create(
        entity=w.a, code="u", name="Unité"
    )
    p = Product.objects.create(entity=w.a, code="PAIN", name="Pain complet", unit=unit, sale_price=500, currency="XAF")
    site, c = online_site(
        w.a,
        [
            {"type": "products", "data": {"title": "Boutique"}},
            {"type": "cart", "data": {"title": "Panier"}},
            {"type": "order_tracking", "data": {}},
        ],
    )
    li = ShopListing.objects.create(entity=w.a, site=site, product=p, description="Cuit le matin")
    assert "Pain complet" in c.get(f"/api/v1/s/{site.slug}/").content.decode()
    r = post(c, site, "cart_add", {"listing": li.pk, "quantity": "3"})
    assert r.status_code == 200 and f"omni_cart_{site.pk}" in r.cookies
    r = post(c, site, "checkout", {"name": "Awa", "phone": "690000000", "delivery": "delivery"})
    assert r.status_code == 422  # address missing
    r = post(c, site, "checkout", {"name": "Awa", "phone": "690000000", "delivery": "pickup"})
    assert r.status_code == 200 and "WEB-" in r.content.decode()
    o = WebOrder.objects.get(site=site)
    assert str(o.total) == "1500.00" and o.lines.count() == 1
    s.confirm(o, actor=w.manager)
    o.refresh_from_db()
    assert o.state == "confirmed" and o.invoice_id
    r = post(c, site, "track_order", {"number": o.number, "code": o.tracking_code})
    assert "confirmée" in r.content.decode()
