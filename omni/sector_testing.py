"""Test helpers of the business modules built on omni.sector: an entity, a product maker, a contact maker."""
from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace

from omni.testing import EntityFactory, UserFactory


def shop_world() -> SimpleNamespace:
    from modules.contacts.models import Contact
    from modules.products.models import Product, UnitOfMeasure

    entity = EntityFactory(name="Entité test", code="TST", currency="XAF", country="CM")
    other = EntityFactory(name="Autre entité", code="OTH", currency="XAF", country="CM")
    unit, _ = UnitOfMeasure.objects.get_or_create(entity=entity, code="u", defaults={"labels": {"fr": "Unité"}})
    n = {"i": 0}

    def product(name="Article", price="1000", cost="600", kind="product", **kw) -> Product:
        n["i"] += 1
        return Product.objects.create(entity=entity, code=f"P{n['i']:04d}", name=name, unit=unit, kind=kind,
                                      sale_price=Decimal(price), purchase_price=Decimal(cost) if cost else None,
                                      currency="XAF", **kw)

    def contact(name="Client", kind="person") -> Contact:
        return Contact.objects.create(entity=entity, name=name, kind=kind)

    return SimpleNamespace(entity=entity, other=other, product=product, contact=contact, user=UserFactory())


def stock_in(w, product, quantity, warehouse=None, lot=None, cost=None):
    from modules.stock import services as stock
    return stock.move(entity=w.entity, product=product, quantity=quantity, kind="receipt",
                      destination=warehouse, lot=lot, unit_cost=cost)
