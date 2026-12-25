"""Module 92 v0.2: put-away rules (capacity, zone, weight), guided put-away, ASN discrepancies and quarantine,
FEFO / FIFO allocation with reservations, short picks, waves, parcels with SSCC, GS1 keys, cycle counts,
holds, billing statements with tariff lines and minimum."""

import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.stock.services import default_warehouse
from modules.warehousing import services as s
from modules.warehousing.models import (
    BillingStatement,
    CycleCount,
    Discrepancy,
    Item,
    Location,
    Movement,
    Order,
    OrderLine,
    Parcel,
    PickTask,
    PutawayTask,
    Receipt,
    ReceiptLine,
    StockUnit,
    StorageAgreement,
    TariffLine,
    ValueAddedService,
    Wave,
    Zone,
)
from modules.warehousing.workflows import (
    agreement_flow,
    count_flow,
    order_flow,
    putaway_flow,
    receipt_flow,
    wave_flow,
)
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world

D = Decimal


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("warehousing")
    w.client = contact(w.a, "Brasserie SA")
    w.agr = agreement_flow.run(
        StorageAgreement.objects.create(
            entity=w.a, customer=w.client, pallet_day_rate=D("500"), handling_in_rate=D("10"), handling_out_rate=D("10")
        ),
        "activate",
        actor=w.manager,
    )
    w.wh = default_warehouse(w.a)
    w.loc1 = Location.objects.create(entity=w.a, warehouse=w.wh, code="A-01-1", capacity_pallets=2)
    w.loc2 = Location.objects.create(entity=w.a, warehouse=w.wh, code="A-01-2", capacity_pallets=2)
    w.item = Item.objects.create(
        entity=w.a,
        customer=w.client,
        sku="BIERE-65",
        description="Bière 65 cl",
        units_per_pallet=100,
        tracks_expiry=True,
    )
    return w


def receive(w, qty, loc, expiry, number, **kw):
    r = Receipt.objects.create(
        entity=w.a, customer=w.client, expected_on=timezone.localdate(), number=number, dock=kw.pop("dock", None)
    )
    ReceiptLine.objects.create(
        entity=w.a,
        receipt=r,
        item=kw.pop("item", w.item),
        expected_quantity=D(qty),
        location=loc,
        expiry_date=expiry,
        lot=number,
        **kw,
    )
    return receipt_flow.run(r, "receive", actor=w.manager)


def order(w, qty, number, **kw):
    o = Order.objects.create(entity=w.a, customer=kw.pop("customer", w.client), consignee="Bar", number=number, **kw)
    OrderLine.objects.create(entity=w.a, order=o, item=w.item, quantity=D(qty))
    return o


def test_contract_defaults(w):
    assert_contract("warehousing")
    assert_defaults_idempotent("warehousing", w.a)


def test_rg01_capacity_and_rg02_expiry_required(w):
    with pytest.raises(Exception, match="RG01"):
        receive(w, "250", w.loc1, dt.date(2030, 1, 1), "R1")  # 3 pallets > 2
    with pytest.raises(Exception, match="RG02"):
        receive(w, "100", w.loc1, None, "R2")


def test_rg01_zone_and_weight(w):
    cold = Item.objects.create(
        entity=w.a,
        customer=w.client,
        sku="VACCIN",
        description="Vaccin",
        storage_condition="cold",
        unit_weight_kg=D("1"),
        units_per_pallet=100,  # 10 units fit on one pallet: only the weight limit can refuse them
    )
    with pytest.raises(Exception, match="RG01"):
        receive(w, "10", w.loc1, None, "C1", item=cold)  # loc1 is not in a cold zone
    zone = Zone.objects.create(entity=w.a, code="F", name="Froid", warehouse=w.wh, kind="cold")
    w.loc2.zone = zone
    w.loc2.max_weight_kg = D("5")
    w.loc2.save()
    assert "weight" in (s.can_store(w.loc2, cold, D("10")) or "")
    assert s.can_store(w.loc2, cold, D("5")) is None


def test_rg09_discrepancies_quarantine_and_rg10_guided_putaway(w):
    dock = Location.objects.create(entity=w.a, warehouse=w.wh, code="QUAI", kind="dock", capacity_pallets=20)
    r = Receipt.objects.create(entity=w.a, customer=w.client, expected_on=timezone.localdate(), number="R9", dock=dock)
    ReceiptLine.objects.create(
        entity=w.a,
        receipt=r,
        item=w.item,
        expected_quantity=D("100"),
        received_quantity=D("90"),
        damaged_quantity=D("5"),
        expiry_date=dt.date.today() + dt.timedelta(days=400),
    )
    receipt_flow.run(r, "arrive", actor=w.manager, data={"truck_plate": "LT-1"})
    receipt_flow.run(r, "receive", actor=w.manager)
    assert sorted(Discrepancy.objects.filter(receipt=r).values_list("kind", flat=True)) == ["damaged", "short"]
    assert StockUnit.objects.get(item=w.item, hold="quarantine").quantity == D("5")
    task = PutawayTask.objects.get(receipt=r)
    assert task.suggested in (w.loc1, w.loc2)
    putaway_flow.run(task, "done", actor=w.manager)
    assert StockUnit.objects.get(pk=task.unit_id).location == task.suggested
    assert s.available(w.item) == D("85")


def test_rg02_fefo_rg03_rg05(w):
    receive(w, "100", w.loc1, dt.date(2030, 6, 1), "LATE")
    receive(w, "100", w.loc2, dt.date(2030, 1, 1), "EARLY")
    o = order(w, "150", "EXP-1")
    order_flow.run(o, "pick", actor=w.manager)
    left = {u.lot: u.quantity for u in StockUnit.objects.filter(item=w.item)}
    assert left == {"LATE": D("50"), "EARLY": D("0")}
    with pytest.raises(Exception, match="RG03"):
        order_flow.run(order(w, "60", "EXP-2"), "pick", actor=w.manager)
    with pytest.raises(Exception, match="RG05"):
        order_flow.run(order(w, "1", "EXP-3", customer=contact(w.a, "Autre")), "pick", actor=w.manager)


def test_rg11_reservation_short_pick_and_cancel(w):
    receive(w, "100", w.loc1, dt.date(2030, 6, 1), "L1")
    o = order_flow.run(order(w, "80", "EXP-4"), "allocate", actor=w.manager)
    assert StockUnit.objects.get(lot="L1").reserved == D("80") and s.available(w.item) == D("20")
    with pytest.raises(Exception, match="RG03"):
        order_flow.run(order(w, "30", "EXP-5"), "allocate", actor=w.manager)
    task = PickTask.objects.get(order=o)
    s.pick_task(task, w.manager, {"picked_quantity": "70"})  # short pick
    u = StockUnit.objects.get(lot="L1")
    assert (u.quantity, u.reserved) == (D("30"), D("0"))
    o2 = order_flow.run(order(w, "10", "EXP-6"), "allocate", actor=w.manager)
    order_flow.run(o2, "cancel", actor=w.manager, data={"reason": "Annulée par le client"})
    assert StockUnit.objects.get(lot="L1").reserved == D("0")


def test_rg02_min_shelf_life_at_shipping(w):
    receive(w, "100", w.loc1, timezone.localdate() + dt.timedelta(days=10), "SHORT")
    with pytest.raises(Exception, match="RG03"):
        order_flow.run(order(w, "10", "EXP-7", min_shelf_life_days=30), "allocate", actor=w.manager)


def test_rg11_wave_and_rg15_parcels_sscc(w, monkeypatch):
    receive(w, "100", w.loc1, dt.date(2030, 6, 1), "W1")
    wave = Wave.objects.create(entity=w.a, number="VAG-1", planned_on=timezone.localdate())
    o1, o2 = order(w, "20", "EXP-8", wave=wave), order(w, "30", "EXP-9", wave=wave)
    wave_flow.run(wave, "release", actor=w.manager)
    assert len(s.pick_list(wave)) == 2
    with pytest.raises(Exception, match="RG11"):
        wave_flow.run(wave, "close", actor=w.manager)
    real = s._p
    monkeypatch.setattr(
        s, "_p", lambda k, e: {"ship.require_parcels": True, "gs1.company_prefix": "0614141"}.get(k, real(k, e))
    )
    for o in (Order.objects.get(pk=o1.pk), Order.objects.get(pk=o2.pk)):
        o = order_flow.run(o, "pick", actor=w.manager)
        with pytest.raises(Exception, match="RG15"):
            order_flow.run(o, "ship", actor=w.manager)
        p = Parcel.objects.create(entity=w.a, order=o, weight_kg=D("12"))
        p.refresh_from_db()
        assert s.sscc_valid(p.sscc)
        order_flow.run(o, "ship", actor=w.manager, data={"tracking_number": "TRK1"})
    wave_flow.run(wave, "close", actor=w.manager)


@pytest.mark.parametrize(
    "code,ok", [("4006381333931", True), ("4006381333932", False), ("96385074", True), ("12345", False)]
)
def test_rg08_gtin(code, ok):
    assert s.gtin_valid(code) is ok


def test_rg08_sscc():
    assert s.sscc_for("0614141", 123456789) == "006141411234567890"
    assert s.sscc_valid("006141411234567890")


def test_rg12_cycle_count(w):
    receive(w, "100", w.loc1, dt.date(2030, 6, 1), "C1")
    c = CycleCount.objects.create(entity=w.a, number="INV-1", planned_on=timezone.localdate())
    c = count_flow.run(c, "start", actor=w.manager)
    ln = c.lines.get()
    ln.counted_quantity = D("90")
    ln.save()
    with pytest.raises(Exception, match="RG12"):
        count_flow.run(c, "validate", actor=w.manager)
    from modules.warehousing.models import DiscrepancyReason

    ln.reason = DiscrepancyReason.objects.get(entity=w.a, code="count")
    ln.save()
    count_flow.run(c, "validate", actor=w.manager)
    assert StockUnit.objects.get(lot="C1").quantity == D("90")
    assert Movement.objects.get(kind="adjust").quantity == D("-10")
    w.loc1.refresh_from_db()
    assert w.loc1.last_counted_on == timezone.localdate()
    assert s.count_accuracy(w.a.pk)["accuracy"] == 0.0


def test_rg14_hold_blocks_allocation(w):
    receive(w, "100", w.loc1, dt.date(2030, 6, 1), "H1")
    u = StockUnit.objects.get(lot="H1")
    s.hold_unit(u, w.manager, {"hold": "blocked", "reason": "Litige client"})
    with pytest.raises(Exception, match="RG03"):
        order_flow.run(order(w, "1", "EXP-10"), "allocate", actor=w.manager)
    s.release_unit(u, w.manager, {"reason": ""})
    order_flow.run(order(w, "1", "EXP-11"), "allocate", actor=w.manager)


def test_rg04_rg06_rg07_billing(w):
    d0 = dt.date(2026, 3, 1)
    Movement.objects.create(entity=w.a, kind="in", customer=w.client, item=w.item, quantity=D("150"), date=d0)
    Movement.objects.create(
        entity=w.a, kind="out", customer=w.client, item=w.item, quantity=D("100"), date=d0 + dt.timedelta(days=5)
    )
    # days 1–5: 2 pallets; days 6–10: 1 pallet → 15 pallet-days
    assert s.pallet_days(entity_id=w.a.pk, customer_id=w.client.pk, start=d0, end=d0 + dt.timedelta(days=9)) == 15
    r = s.bill_period(w.agr, w.manager, {"start": "2026-03-01", "end": "2026-03-10"})
    assert r["pallet_days"] == 15 and D(r["total"]) == D("10000.00")  # 7 500 + 1 500 + 1 000
    with pytest.raises(Exception, match="RG07"):
        s.bill_period(
            StorageAgreement.objects.get(pk=w.agr.pk), w.manager, {"start": "2026-03-05", "end": "2026-03-31"}
        )


def test_rg13_rg16_services_and_minimum(w):
    w.agr.minimum_monthly = D("50000")
    w.agr.save()
    t = TariffLine.objects.create(entity=w.a, agreement=w.agr, kind="service", label="Étiquetage", rate=D("50"))
    v = ValueAddedService(entity=w.a, agreement=w.agr, tariff=t, date=dt.date(2026, 4, 3), quantity=D("200"))
    s.validate_service(v)
    v.save()
    r = s.bill_period(w.agr, w.manager, {"start": "2026-04-01", "end": "2026-04-30"})
    st = BillingStatement.objects.get(agreement=w.agr)
    assert st.services_amount == D("10000") and st.minimum_adjustment == D("40000")
    assert D(r["total"]) >= D("50000")


def test_api_isolation(w):
    assert w.api.get("/api/v1/warehousing/locations").json()["total"] == 2
    assert w.api_nobody.get("/api/v1/warehousing/items").json()["total"] == 0
    assert w.api_b.get(f"/api/v1/warehousing/items/{w.item.pk}").status_code == 404
