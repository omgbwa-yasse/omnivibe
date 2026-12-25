"""Module 55 Station-service.

RG01 a pump belongs to one open shift at a time; the opening index is the pump's current index;
RG02 at closing, closing index ≥ opening index; litres = closing − opening; amount = litres × price;
RG03 litres sold leave the tank (stock issue) and the shift is invoiced to "client comptoir" via 17 Ventes;
RG04 cash shortage = declared cash − amount due; RG05 a delivery never exceeds the tank's free capacity;
RG06 a dip compares measured with book volume; |variance| > P01 % of book volume emits fuel.tank_variance.
"""
from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from modules.sales import services as sales
from modules.stock import services as stock
from omni.core.settings import get_setting
from omni.sector import ZERO, D, RuleError, cents, emit, transition

from .models import Delivery, Pump, PumpReading, Shift, Tank, TankDip


@transaction.atomic
def open_shift(*, entity, team: str, pumps: list[Pump], attendant=None, actor=None) -> Shift:
    busy = PumpReading.objects.filter(pump__in=pumps, shift__state="open").values_list("pump__code", flat=True)
    if busy:
        raise RuleError("RG01", f"Pompes déjà en service : {', '.join(busy)}.")
    sh = Shift.objects.create(entity=entity, team=team, attendant=attendant, started_at=timezone.now(),
                              created_by=actor)
    for p in pumps:
        PumpReading.objects.create(entity=entity, shift=sh, pump=p, opening_index=p.current_index,
                                   unit_price=p.tank.product.sale_price)
    return sh


@transaction.atomic
def close_shift(sh: Shift, *, closing: dict, cash_declared, actor=None) -> Shift:
    """`closing` = {pump_id: closing_index}."""
    transition(sh, "closed", allowed={"open"}, action="close")
    total = ZERO
    lines = []
    for r in sh.readings.select_related("pump__tank__product"):
        idx = D(closing.get(str(r.pump_id), closing.get(r.pump_id, r.opening_index)))
        if idx < r.opening_index:
            raise RuleError("RG02", f"Index de fermeture inférieur à l'ouverture (pompe {r.pump.code}).")
        r.closing_index, r.litres = idx, idx - r.opening_index
        r.amount = cents(r.litres * r.unit_price)
        r.save()
        Pump.objects.filter(pk=r.pump_id).update(current_index=idx)
        if r.litres:
            tank = r.pump.tank
            stock.move(entity=sh.entity, product=tank.product, quantity=r.litres, kind="issue",
                       source=tank.warehouse, reference=f"shift:{sh.pk}", actor=actor)
            lines.append({"product": tank.product, "label": f"{tank.product.name} — pompe {r.pump.code}",
                          "quantity": r.litres, "unit_price": r.unit_price})
        total += r.amount
    sh.amount_due, sh.cash_declared = total, D(cash_declared)
    sh.shortage = sh.cash_declared - total
    sh.ended_at = timezone.now()
    if lines:
        sh.invoice = sales.create_invoice(entity=sh.entity, lines=lines, origin=f"fuel_shift:{sh.pk}", actor=actor)
        sales.register_payment(sh.invoice, amount=min(sh.cash_declared, sh.invoice.total), method="cash",
                               actor=actor)
    sh.save()
    emit("fuel.shift_closed", sh, amount_due=str(total), shortage=str(sh.shortage))
    return sh


@transaction.atomic
def receive_delivery(*, tank: Tank, volume, unit_cost, supplier=None, delivery_note: str = "", actor=None):
    free = tank.capacity - stock.available(tank.product, tank.warehouse)
    if D(volume) > free:
        raise RuleError("RG05", f"Capacité libre de la cuve insuffisante ({free} L).", "volume")
    stock.move(entity=tank.entity, product=tank.product, quantity=volume, kind="receipt",
               destination=tank.warehouse, unit_cost=unit_cost, reference=delivery_note, actor=actor)
    d = Delivery.objects.create(entity=tank.entity, tank=tank, supplier=supplier, date=timezone.now(),
                                volume=D(volume), unit_cost=D(unit_cost), delivery_note=delivery_note,
                                created_by=actor)
    emit("fuel.delivery_received", d, volume=str(volume))
    return d


@transaction.atomic
def record_dip(*, tank: Tank, measured_volume, actor=None) -> TankDip:
    book = stock.available(tank.product, tank.warehouse)
    dip = TankDip.objects.create(entity=tank.entity, tank=tank, measured_at=timezone.now(),
                                 measured_volume=D(measured_volume), book_volume=book,
                                 variance=D(measured_volume) - book, created_by=actor)
    limit = D(get_setting("fuel_station", "tank.variance_alert_percent", entity=tank.entity))
    if book and abs(dip.variance) * 100 / book > limit:
        emit("fuel.tank_variance", dip, variance=str(dip.variance))
    return dip


def low_tanks(entity) -> list[Tank]:
    return [t for t in Tank.objects.filter(entity=entity) if stock.available(t.product, t.warehouse) <= t.alert_level]
