"""Add-ons of module 77 on intervention_closed: parts out of stock (P07) and invoice (P08), once each."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from modules.field_service import permissions as P
from modules.field_service.models import InterventionPart
from modules.field_service.services import interventions as svc
from modules.products.models import Product, UnitOfMeasure
from modules.sales.models import SalesDocument
from modules.stock import services as stock
from omni.core.settings import set_setting
from omni.testing import PositionFactory, holder

from .test_services import SIG, _finish


def _product(co, price="15000"):
    return Product.objects.create(entity=co.ent, code="R32", name="Gaz R32 (kg)", sale_price=Decimal(price),
                                  unit=UnitOfMeasure.objects.filter(entity=co.ent).first(), currency="XAF")


def test_unknown_product_refused(co):
    with pytest.raises(ValidationError):
        _finish(co, co.scheduled(), parts=[{"label": "X", "quantity": "1",
                                            "product_id": "00000000-0000-0000-0000-000000000001"}])


def test_closed_moves_stock_and_invoices_once(co, django_capture_on_commit_callbacks):
    admin = holder(PositionFactory(unit=co.north, title="Admin SAV"), P.ADMIN)
    for key in ("stock.consume_parts", "billing.enabled"):
        set_setting("field_service", key, True, actor=admin, target_id=co.ent.id)
    co.repair.hourly_rate = Decimal("10000")
    co.repair.save(update_fields=["hourly_rate"])
    gas = _product(co)
    stock.move(entity=co.ent, product=gas, quantity=10, kind="receipt", reference="init")
    i = _finish(co, co.scheduled(), parts=[{"label": "Gaz R32", "quantity": "1.5", "unit_cost": "12000",
                                            "product_id": gas.pk},
                                           {"label": "Joint", "quantity": "2", "unit_cost": "500"}])
    with django_capture_on_commit_callbacks(execute=True):
        i = svc.validate_intervention(actor=co.dispatcher, intervention=i)
    i.refresh_from_db()
    assert stock.available(gas) == Decimal("8.5")
    assert InterventionPart.objects.get(intervention=i, product=gas).stock_moved
    inv = SalesDocument.objects.get(entity=co.ent, origin=f"field_service:{i.number}")
    assert i.invoice_ref and inv.customer_id == co.customer.id
    labels = list(inv.lines.values_list("label", "unit_price"))
    assert ("Gaz R32", Decimal("15000.00")) in labels and ("Joint", Decimal("500.00")) in labels

    from modules.field_service.services import addons
    addons.on_closed("field_service.intervention_closed", {"id": str(i.id), "actor_id": co.dispatcher.pk})
    assert stock.available(gas) == Decimal("8.5")
    assert SalesDocument.objects.filter(origin=f"field_service:{i.number}").count() == 1


def test_off_by_default_and_not_billable(co, django_capture_on_commit_callbacks):
    i = _finish(co, co.scheduled(), parts=[{"label": "Joint", "quantity": "1", "unit_cost": "500"}])
    with django_capture_on_commit_callbacks(execute=True):
        i = svc.validate_intervention(actor=co.dispatcher, intervention=i, billable=False)
    i.refresh_from_db()
    assert i.invoice_ref == "" and not SalesDocument.objects.filter(entity=co.ent).exists()


def test_offline_times_kept_and_bounded(co):
    from django.utils import timezone

    i = co.scheduled()
    before = timezone.now() - dt.timedelta(hours=2)
    with pytest.raises(ValidationError):
        svc.arrive(actor=co.paul, intervention=i, occurred_at=(timezone.now() - dt.timedelta(days=4)).isoformat())
    with pytest.raises(ValidationError):
        svc.arrive(actor=co.paul, intervention=i, occurred_at=(timezone.now() + dt.timedelta(hours=1)).isoformat())
    i = svc.arrive(actor=co.paul, intervention=i, occurred_at=before.isoformat())
    assert abs((i.arrived_at - before).total_seconds()) < 1
    with pytest.raises(ValidationError):                    # not before the arrival
        svc.complete_intervention(actor=co.paul, intervention=i, report="ok", checklist=co.checklist,
                                  signature=SIG, signed_by="Mme Ngo",
                                  occurred_at=(before - dt.timedelta(minutes=5)).isoformat())
    done = before + dt.timedelta(minutes=45)
    i = svc.complete_intervention(actor=co.paul, intervention=i, report="ok", checklist=co.checklist,
                                  signature=SIG, signed_by="Mme Ngo", occurred_at=done.isoformat())
    assert abs((i.finished_at - done).total_seconds()) < 1
