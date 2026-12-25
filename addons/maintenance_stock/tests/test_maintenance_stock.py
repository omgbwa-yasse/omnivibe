"""Add-on maintenance_stock: RG01–RG03."""

from decimal import Decimal

import pytest

from addons.maintenance_stock import services as s
from addons.maintenance_stock.models import Issue
from modules.maintenance.services import assets, work
from modules.maintenance.tests.conftest import plant  # noqa: F401 — fixture reused
from modules.maintenance.tests.test_services import codes, run
from modules.products.models import Product, UnitOfMeasure
from modules.stock import services as stock

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(plant, django_capture_on_commit_callbacks):  # noqa: F811
    unit, _ = UnitOfMeasure.objects.get_or_create(entity=plant.ent, code="u", defaults={"labels": {"fr": "Unité"}})
    plant.joint = assets.create_spare_part(actor=plant.manager, entity_id=plant.ent.id, code="JNT-50", name="Joint 50")
    plant.filtre = assets.create_spare_part(actor=plant.manager, entity_id=plant.ent.id, code="FLT-1", name="Filtre")
    plant.prod = Product.objects.create(
        entity=plant.ent, code="JNT-50", name="Joint 50 mm", unit=unit, kind="product", sale_price=0, currency="XAF"
    )
    stock.move(entity=plant.ent, product=plant.prod, quantity=10, kind="receipt", unit_cost=Decimal("1500"))
    plant.cap = django_capture_on_commit_callbacks
    return plant


def test_rg01_rg02_rg03_issue_on_completion(w):
    wo = run(w, w.wo())
    work.add_part_usage(actor=w.technician, work_order=wo, part=w.joint, quantity=Decimal("2"))
    work.add_part_usage(actor=w.technician, work_order=wo, part=w.filtre, quantity=Decimal("1"))
    with w.cap(execute=True):
        work.complete_work_order(actor=w.technician, work_order=wo, report="Joint changé", **codes(w))
    assert stock.available(w.prod) == Decimal("8")
    states = dict(Issue.objects.values_list("usage__part__code", "state"))
    assert states == {"JNT-50": "issued", "FLT-1": "blocked"}
    assert s.retry(w.ent.pk) == 0  # filter still unlinked
    filtre = Product.objects.create(
        entity=w.ent, code="F-01", name="Filtre à huile", unit=w.prod.unit, kind="product", sale_price=0, currency="XAF"
    )
    stock.move(entity=w.ent, product=filtre, quantity=3, kind="receipt", unit_cost=Decimal("800"))
    s.link(w.filtre, filtre.pk)
    assert s.retry(w.ent.pk) == 1 and stock.available(filtre) == Decimal("2")
    assert s.retry(w.ent.pk) == 0  # issued once
