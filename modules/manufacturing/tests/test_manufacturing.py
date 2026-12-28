"""Module 144: BOM explosion, confirmation, operations, consumption, lot, cost price, scrap, OEE."""

import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.manufacturing import services as s
from modules.manufacturing.models import (
    Bom,
    BomLine,
    ControlPoint,
    Downtime,
    DowntimeReason,
    ManufacturingOrder,
    QualityCheck,
    RoutingStep,
    Workcenter,
)
from modules.manufacturing.workflows import bom_flow, order_flow
from modules.stock.services import available
from omni.vertical_testing import (
    assert_contract,
    assert_dashboard,
    assert_defaults_idempotent,
    product,
    stock_in,
    world,
)


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("manufacturing")
    w.wc = Workcenter.objects.get(entity=w.a, code="atelier")
    Workcenter.objects.filter(pk=w.wc.pk).update(hourly_cost=Decimal("6000"))
    w.chair = product(w.a, "Chaise", price="25000", cost="")
    w.wood = product(w.a, "Planche", cost="2000")
    w.screw = product(w.a, "Vis", cost="10")
    stock_in(w.a, w.wood, 100)
    stock_in(w.a, w.screw, 1000)
    w.bom = Bom.objects.create(entity=w.a, code="CH", product=w.chair, quantity=Decimal("1"))
    BomLine.objects.create(entity=w.a, bom=w.bom, component=w.wood, quantity=Decimal("4"))
    BomLine.objects.create(entity=w.a, bom=w.bom, component=w.screw, quantity=Decimal("20"), scrap_rate=Decimal("10"))
    RoutingStep.objects.create(
        entity=w.a, bom=w.bom, sequence=10, name="Découpe", workcenter=w.wc, minutes=Decimal("30")
    )
    RoutingStep.objects.create(
        entity=w.a, bom=w.bom, sequence=20, name="Assemblage", workcenter=w.wc, minutes=Decimal("30")
    )
    return w


def order(w, qty="10"):
    bom_flow.run(w.bom, "activate", actor=w.manager)
    return ManufacturingOrder.objects.create(entity=w.a, bom=w.bom, quantity=Decimal(qty))


def test_contract_defaults_dashboard(w):
    assert_contract("manufacturing")
    assert_defaults_idempotent("manufacturing", w.a)
    assert_dashboard("manufacturing")


def test_rg01_rg02_bom_rules(w):
    with pytest.raises(Exception, match="RG01"):
        s.validate_bom_line(BomLine(entity=w.a, bom=w.bom, component=w.chair, quantity=Decimal("1")))
    empty = Bom.objects.create(entity=w.a, code="E", product=w.chair)
    with pytest.raises(Exception, match="RG02"):
        bom_flow.run(empty, "activate", actor=w.manager)
    bom_flow.run(w.bom, "activate", actor=w.manager)
    with pytest.raises(Exception, match="RG02"):
        s.validate_bom_line(
            BomLine(entity=w.a, bom=Bom.objects.get(pk=w.bom.pk), component=w.wood, quantity=Decimal("1"))
        )


def test_rg03_explosion_with_loss_and_standard_cost(w):
    needs = dict(s.explode(w.bom, Decimal("10")))
    assert needs[w.wood] == Decimal("40.000") and needs[w.screw] == Decimal("220.000")
    assert s.bom_cost(w.bom)["total"] == "14220.00"  # 8 000 + 220 + 1 h × 6 000


def test_full_cycle_lot_and_cost_price(w):
    mo = order(w)
    mo = order_flow.run(mo, "confirm", actor=w.manager)
    assert mo.components.count() == 2 and mo.work_orders.count() == 2
    assert mo.planned_cost == Decimal("142200.00")
    first, second = mo.work_orders.order_by("sequence")
    with pytest.raises(Exception, match="RG06"):  # strict sequence
        s.start_work_order(second, w.manager, {})
    for wo in (first, second):
        s.start_work_order(wo, w.manager, {"operator": "Paul"})
        wo.refresh_from_db()
        s.finish_work_order(wo, w.manager, {"actual_minutes": "300", "good_quantity": "10"})
    assert ManufacturingOrder.objects.get(pk=mo.pk).status == "in_progress"
    mo = order_flow.run(mo, "finish", actor=w.manager)
    assert mo.status == "done" and mo.produced_quantity == Decimal("10")
    assert available(w.wood) == Decimal("60") and available(w.screw) == Decimal("780")
    assert available(w.chair) == Decimal("10")
    assert mo.labour_cost == Decimal("60000.00") and mo.unit_cost == Decimal("14220.00")
    assert s.trace(mo)["lot"] == mo.number and len(s.trace(mo)["components"]) == 2
    assert s.variance(mo)["gap"] == "0.00"


def test_rg08_blocking_quality_check(w):
    mo = order_flow.run(order(w), "confirm", actor=w.manager)
    QualityCheck.objects.create(
        entity=w.a,
        order=mo,
        point=ControlPoint.objects.get(entity=w.a, code="cuisson"),
        result="fail",
        date=timezone.localdate(),
    )
    with pytest.raises(Exception, match="RG08"):
        order_flow.run(mo, "finish", actor=w.manager)


def test_rg05_availability_and_rg10_cancel(w, settings):
    from omni.core.settings import set_setting

    set_setting("manufacturing", "order.require_availability", True, actor=w.manager, target_id=w.a.pk)
    with pytest.raises(Exception, match="RG05"):
        order_flow.run(order(w, "100"), "confirm", actor=w.manager)
    mo = ManufacturingOrder.objects.create(entity=w.a, bom=w.bom, quantity=Decimal("2"))
    mo = order_flow.run(mo, "confirm", actor=w.manager)
    wo = mo.work_orders.order_by("sequence").first()
    s.start_work_order(wo, w.manager, {})
    wo.refresh_from_db()
    s.finish_work_order(wo, w.manager, {"actual_minutes": "10", "good_quantity": "2"})
    with pytest.raises(Exception, match="RG10"):
        order_flow.run(mo, "cancel", actor=w.manager, data={"reason": "erreur"})


def test_rg12_oee(w):
    mo = order_flow.run(order(w), "confirm", actor=w.manager)
    for wo in mo.work_orders.order_by("sequence"):
        s.start_work_order(wo, w.manager, {})
        wo.refresh_from_db()
        s.finish_work_order(wo, w.manager, {"actual_minutes": "300", "good_quantity": "9", "scrap_quantity": "1"})
    today = timezone.localdate()
    Downtime.objects.create(
        entity=w.a,
        workcenter=w.wc,
        reason=DowntimeReason.objects.get(entity=w.a, code="panne"),
        date=today,
        minutes=Decimal("48"),
    )
    r = s.oee(w.wc, today, today)
    assert r["availability"] == "90.0" and r["performance"] == "100.0" and r["quality"] == "90.0"
    assert r["oee"] == "81.0"


def test_api_and_isolation(w):
    bom_flow.run(w.bom, "activate", actor=w.manager)
    body = {"entity_id": w.a.pk, "bom_id": w.bom.pk, "quantity": "5"}
    r = w.api.post("/api/v1/manufacturing/orders", body, format="json")
    assert r.status_code == 201, r.content
    assert r.json()["number"].startswith("OF-")
    assert w.api_b.get("/api/v1/manufacturing/orders").json()["total"] == 0
    assert w.api_nobody.get("/api/v1/manufacturing/boms").json()["total"] == 0
    assert dt.date.today()
