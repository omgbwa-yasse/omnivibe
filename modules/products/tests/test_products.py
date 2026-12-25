"""Module 120 — catalogue: create, code, prices, archive, rights, purchase price, references, API, search, import."""
from __future__ import annotations

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from modules.products import permissions as P
from modules.products import services as svc
from modules.products.models import Product, ProductCategory, UnitOfMeasure
from omni import search
from omni.core.errors import InvalidTransition
from omni.core.models import AuditLog
from omni.core.permissions import PermissionDenied
from omni.events import bus
from omni.testing import EntityFactory, PositionFactory, UnitFactory, UserFactory, holder


@pytest.fixture
def shop(db):
    entity = EntityFactory(code="DLA", currency="XAF")
    other = EntityFactory()
    unit = UnitFactory(entity=entity)
    manager = holder(PositionFactory(unit=unit), *P.ALL)
    seller = holder(PositionFactory(unit=unit), P.VIEW)
    outsider = holder(PositionFactory(unit=UnitFactory(entity=other)), *P.ALL)
    return type("Shop", (), dict(entity=entity, other=other, manager=manager, seller=seller, outsider=outsider))


def make(shop, name="Ramette papier A4", **kw):
    return svc.create_product(actor=shop.manager, entity_id=shop.entity.pk, name=name, **kw)


def test_new_entity_receives_units_and_categories(shop):
    assert UnitOfMeasure.objects.filter(entity=shop.entity).count() == 9
    assert set(ProductCategory.objects.filter(entity=shop.entity).values_list("code", flat=True)) == {
        "goods", "supplies", "services"}


def test_a01_automatic_code_default_unit_currency_and_audit(shop, django_capture_on_commit_callbacks):
    seen = []
    bus.subscribe("product.created", lambda e, p: seen.append(p))
    with django_capture_on_commit_callbacks(execute=True):
        a = make(shop, sale_price="3 500,5")
    b = make(shop, name="Stylo")
    assert (a.code, b.code) == ("P-00001", "P-00002")
    assert a.unit.code == "u" and a.currency == "XAF" and a.sale_price == Decimal("3500.50")
    assert seen[-1]["code"] == "P-00001"
    assert AuditLog.objects.filter(action="product.created", object_id=str(a.pk)).exists()
    s = make(shop, name="Maintenance", kind="service", code="SRV-1", unit_id=UnitOfMeasure.objects.get(
        entity=shop.entity, code="h").pk, currency="eur")
    assert s.code == "SRV-1" and s.currency == "EUR"


@pytest.mark.parametrize("kw,field", [({"name": " "}, "name"), ({"sale_price": "-1"}, "sale_price"),
                                      ({"sale_price": "abc"}, "sale_price"), ({"currency": "EU"}, "currency"),
                                      ({"kind": "x"}, "kind"), ({"unit_id": 999999}, "unit"),
                                      ({"category_id": 999999}, "category"), ({"color": "red"}, "color")])
def test_a01_validation(shop, kw, field):
    kw = {"name": "Article", **kw}
    with pytest.raises(ValidationError) as e:
        svc.create_product(actor=shop.manager, entity_id=shop.entity.pk, **kw)
    assert field in e.value.message_dict


def test_unique_code_and_barcode(shop):
    make(shop, code="A1", barcode="123")
    with pytest.raises(ValidationError, match="code"):
        make(shop, name="Autre", code="A1")
    with pytest.raises(ValidationError) as e:
        make(shop, name="Autre", barcode="123")
    assert "barcode" in e.value.message_dict
    svc.create_product(actor=shop.outsider, entity_id=shop.other.pk, name="Ailleurs", code="A1", barcode="123")


def test_a03_price_change_is_journaled_and_emitted(shop, django_capture_on_commit_callbacks):
    p = make(shop, sale_price="100", purchase_price="60")
    seen = []
    bus.subscribe("product.price_changed", lambda e, pl: seen.append(pl))
    with django_capture_on_commit_callbacks(execute=True):
        svc.update_product(actor=shop.manager, product=p, sale_price="120", name="Ramette A4 80 g")
    log = AuditLog.objects.filter(action="product.updated", object_id=str(p.pk)).latest("at")
    assert log.data["prices"] == {"sale_price": ["100.00", "120.00"]} and "name" in log.data["fields"]
    assert seen and seen[-1]["old_price"] == "100.00"


def test_a04_a05_archive_restore_and_forbidden_transitions(shop):
    p = make(shop)
    svc.archive_product(actor=shop.manager, product=p)
    with pytest.raises(InvalidTransition):
        svc.archive_product(actor=shop.manager, product=p)
    with pytest.raises(InvalidTransition):
        svc.update_product(actor=shop.manager, product=p, name="x")
    svc.restore_product(actor=shop.manager, product=p)
    with pytest.raises(InvalidTransition):
        svc.restore_product(actor=shop.manager, product=p)


def test_rights(shop):
    p = make(shop)
    for call in (lambda: svc.create_product(actor=shop.seller, entity_id=shop.entity.pk, name="x"),
                 lambda: svc.update_product(actor=shop.seller, product=p, name="x"),
                 lambda: svc.archive_product(actor=shop.seller, product=p),
                 lambda: svc.save_reference(actor=shop.seller, model=UnitOfMeasure, entity_id=shop.entity.pk,
                                            code="t", label_fr="Tonne")):
        with pytest.raises(PermissionDenied):
            call()


def test_a06_references_and_inactive_unit(shop):
    t = svc.save_reference(actor=shop.manager, model=UnitOfMeasure, entity_id=shop.entity.pk, code="T",
                           label_fr="Tonne")
    assert t.code == "t" and t.labels == {"fr": "Tonne", "en": "Tonne"}
    with pytest.raises(ValidationError):
        svc.save_reference(actor=shop.manager, model=UnitOfMeasure, entity_id=shop.entity.pk, code="t",
                           label_fr="Doublon")
    with pytest.raises(ValidationError):
        svc.save_reference(actor=shop.manager, model=UnitOfMeasure, entity_id=shop.entity.pk, code="a b",
                           label_fr="")
    p = make(shop, unit_id=t.pk)
    svc.save_reference(actor=shop.manager, model=UnitOfMeasure, entity_id=shop.entity.pk, code="t",
                       label_fr="Tonne", is_active=False, item_id=t.pk)
    p.refresh_from_db()
    assert p.unit_id == t.pk                                    # existing products keep it
    with pytest.raises(ValidationError):
        make(shop, name="Nouveau", unit_id=t.pk)


def test_configuration_checks(shop):
    from modules.products.settings import has_unit, pattern_valid
    assert has_unit(shop.entity.pk) and pattern_valid(shop.entity.pk)
    UnitOfMeasure.objects.filter(entity=shop.entity).update(is_active=False)
    assert not has_unit(shop.entity.pk)


def api(user) -> APIClient:
    c = APIClient()
    c.force_authenticate(user)
    return c


def test_api_crud_masking_isolation_and_n_plus_one(shop):
    e = shop.entity.pk
    r = api(shop.manager).post("/api/v1/products/items", {"entity_id": e, "name": "Cahier", "sale_price": "500",
                                                          "purchase_price": "300"}, format="json")
    assert r.status_code == 201 and r.json()["code"] == "P-00001" and r.json()["unit"]["code"] == "u"
    pid = r.json()["id"]
    assert r.json()["allowed_actions"] == ["update", "archive"]
    assert api(shop.seller).get(f"/api/v1/products/items/{pid}").json()["purchase_price"] is None
    assert api(shop.manager).get(f"/api/v1/products/items/{pid}").json()["purchase_price"] == "300.00"
    assert api(shop.outsider).get(f"/api/v1/products/items/{pid}").status_code == 404
    assert api(shop.seller).post("/api/v1/products/items", {"entity_id": e, "name": "x"},
                                 format="json").status_code == 403
    assert api(shop.manager).post("/api/v1/products/items", {"entity_id": e, "name": ""},
                                  format="json").status_code == 422
    assert api(shop.manager).post("/api/v1/products/items", {"entity_id": shop.other.pk, "name": "x"},
                                  format="json").status_code == 404
    r = api(shop.manager).patch(f"/api/v1/products/items/{pid}", {"sale_price": "550"}, format="json")
    assert r.json()["sale_price"] == "550.00"
    assert api(shop.manager).post(f"/api/v1/products/items/{pid}/archive").json()["is_active"] is False
    assert api(shop.manager).get("/api/v1/products/items").json()["total"] == 0
    assert api(shop.manager).get("/api/v1/products/items?state=archived").json()["total"] == 1
    assert api(shop.manager).post(f"/api/v1/products/items/{pid}/archive").status_code == 409
    api(shop.manager).post(f"/api/v1/products/items/{pid}/restore")
    assert len(api(shop.manager).get(f"/api/v1/products/items/{pid}/history").json()) >= 4

    for i in range(3):
        make(shop, name=f"Article {i}")
    client = api(shop.seller)
    with CaptureQueriesContext(connection) as few:
        client.get("/api/v1/products/items")
    for i in range(10):
        make(shop, name=f"Encore {i}")
    with CaptureQueriesContext(connection) as many:
        assert client.get("/api/v1/products/items?q=e&kind=product").status_code == 200
    assert len(many) == len(few)


def test_api_references(shop):
    e = shop.entity.pk
    units = api(shop.seller).get(f"/api/v1/products/units?entity={e}").json()
    assert len(units) == 9 and {"code", "label", "in_use"} <= set(units[0])
    r = api(shop.manager).post("/api/v1/products/categories", {"entity_id": e, "code": "food", "label_fr": "Vivres"},
                               format="json")
    assert r.status_code == 200
    cid = r.json()["id"]
    r = api(shop.manager).patch(f"/api/v1/products/categories/{cid}", {"entity_id": e, "code": "food",
                                                                      "label_fr": "Vivres", "is_active": False},
                                format="json")
    assert r.json()["is_active"] is False
    assert api(shop.outsider).get(f"/api/v1/products/units?entity={e}").status_code == 404
    reader = UserFactory()
    assert api(reader).get(f"/api/v1/products/units?entity={e}").status_code == 404


def test_search_and_import(shop):
    make(shop, name="Ramette papier A4", barcode="3017620422003")
    hits = search.search(user=shop.seller, query="3017620422003")["products"]
    assert hits[0]["title"] == "P-00001 — Ramette papier A4"
    from modules.data_import import services as imports
    raw = ("Désignation;Catégorie;Unité;Prix de vente;Nature\nCartouche encre;Fournitures;Unité;12000;Produit\n"
           "Installation;;Heure;25000;Prestation\nSans prix;Inconnue;;;\n").encode()
    job = imports.analyse(actor=shop.manager, entity_id=shop.entity.pk, importer_code="products", file_name="p.csv",
                          raw=raw)
    assert job.mapping == {"name": 0, "category": 1, "unit": 2, "sale_price": 3, "kind": 4}
    r = imports.run(actor=shop.manager, job=job, mapping=job.mapping, dry_run=False)
    assert r["created"] == 2 and r["errors"][0]["row"] == 4
    srv = Product.objects.get(name="Installation")
    assert srv.kind == "service" and srv.unit.code == "h" and srv.sale_price == Decimal("25000")
