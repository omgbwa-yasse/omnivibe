"""Module 91 Concessionnaire auto.

RG01 a test drive needs a vehicle in stock and a driving licence, without overlap for that vehicle;
RG02 an accepted trade-in enters stock as a used vehicle at its valuation; RG03 reserving a sale reserves the
vehicle (only from in stock); RG04 financed amount = price − trade-in − down payment; monthly payment by the
annuity formula M = P·r/(1−(1+r)^−n), r = annual rate/12 (P/n when the rate is 0);
RG05 delivery invoices the price (trade-in deducted on the invoice) and marks the vehicle sold;
RG06 cancelling a reservation frees the vehicle.
"""
from __future__ import annotations

from decimal import Decimal

from django.db import transaction

from modules.sales import services as sales
from omni.sector import ZERO, D, RuleError, cents, emit, transition

from .models import TestDrive, TradeIn, Vehicle, VehicleSale

V = Vehicle.State


@transaction.atomic
def book_test_drive(*, vehicle: Vehicle, customer, start, end, licence_number: str, actor=None) -> TestDrive:
    if vehicle.state != V.IN_STOCK:
        raise RuleError("RG01", "Véhicule indisponible.")
    if not licence_number.strip():
        raise RuleError("RG01", "Permis de conduire obligatoire.", "licence_number")
    if TestDrive.objects.filter(vehicle=vehicle, state="booked", start__lt=end, end__gt=start).exists():
        raise RuleError("RG01", "Créneau déjà réservé pour ce véhicule.")
    td = TestDrive.objects.create(entity=vehicle.entity, vehicle=vehicle, customer=customer, start=start, end=end,
                                  licence_number=licence_number, created_by=actor)
    emit("car.test_drive_booked", td)
    return td


@transaction.atomic
def accept_trade_in(t: TradeIn, *, actor=None) -> TradeIn:
    transition(t, "accepted", allowed={"proposed"}, action="accept")
    t.stock_vehicle = Vehicle.objects.create(entity=t.entity, vin=t.vin, make=t.make, model=t.model, year=t.year,
                                             mileage=t.mileage, condition="used", purchase_cost=t.valuation,
                                             list_price=cents(t.valuation * Decimal("1.15")))
    t.save()
    emit("car.trade_in_accepted", t)
    return t


def monthly_payment(principal, months: int, annual_rate) -> Decimal:
    principal, r = D(principal), D(annual_rate) / 100 / 12
    if months <= 0 or principal <= 0:
        return ZERO
    if r == 0:
        return cents(principal / months)
    return cents(principal * r / (1 - (1 + r) ** -months))


@transaction.atomic
def reserve(*, vehicle: Vehicle, customer, price=None, trade_in: TradeIn | None = None, down_payment=0,
            lender: str = "", months: int = 0, annual_rate=0, actor=None) -> VehicleSale:
    vehicle = Vehicle.objects.select_for_update().get(pk=vehicle.pk)
    transition(vehicle, V.RESERVED, allowed={V.IN_STOCK}, action="reserve")
    vehicle.save(update_fields=["state", "updated_at"])
    if trade_in and trade_in.state != "accepted":
        raise RuleError("RG02", "La reprise doit être acceptée.")
    price = D(price) if price is not None else vehicle.list_price
    financed = price - (trade_in.valuation if trade_in else ZERO) - D(down_payment)
    if financed < 0:
        raise RuleError("RG04", "Reprise et apport dépassent le prix.")
    sale = VehicleSale.objects.create(entity=vehicle.entity, vehicle=vehicle, customer=customer, price=price,
                                      trade_in=trade_in, down_payment=D(down_payment), lender=lender, months=months,
                                      annual_rate=D(annual_rate),
                                      monthly_payment=monthly_payment(financed, months, annual_rate),
                                      created_by=actor)
    return sale


@transaction.atomic
def deliver(sale: VehicleSale, *, actor=None) -> VehicleSale:
    transition(sale, "delivered", allowed={"reserved"}, action="deliver")
    v = sale.vehicle
    lines = [{"label": f"{v.make} {v.model} {v.year} — VIN {v.vin}", "unit_price": sale.price}]
    inv = sales.create_invoice(entity=sale.entity, customer=sale.customer, lines=lines, origin=f"car:{sale.pk}",
                               actor=actor)
    if sale.trade_in:
        sales.register_payment(inv, amount=sale.trade_in.valuation, method="trade_in", actor=actor)
    sale.invoice = inv
    v.state = V.SOLD
    v.save(update_fields=["state", "updated_at"])
    sale.save()
    emit("car.sold", sale, price=str(sale.price))
    return sale


@transaction.atomic
def cancel(sale: VehicleSale, *, actor=None) -> VehicleSale:
    transition(sale, "cancelled", allowed={"reserved"}, action="cancel")
    Vehicle.objects.filter(pk=sale.vehicle_id).update(state=V.IN_STOCK)
    sale.save()
    return sale
