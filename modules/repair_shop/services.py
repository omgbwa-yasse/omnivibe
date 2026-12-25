"""Module 115 Atelier de réparation.

RG01 reception numbers the ticket; when the same serial number had a repair delivered whose warranty
(P02 days) is still running, the new ticket is linked to it and will be free; RG02 diagnosis records the
diagnosis, labour and parts (catalogue prices) and waits for approval; RG03 approval required before
consuming parts; refusal → device returned with only the diagnosis fee P03 (if any); RG04 repairing consumes
the parts from stock (19); RG05 delivery invoices labour + parts (0 under warranty), sets warranty until
= delivery + P02 days; RG06 an unrepairable device is returned with the diagnosis fee.
"""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.utils import timezone

from modules.sales import services as sales
from modules.stock import services as stock
from omni.core.settings import get_setting
from omni.sector import D, assign_number, emit, transition

from .models import PartLine, RepairTicket

T = RepairTicket.State


def warranty_source(entity, serial: str) -> RepairTicket | None:
    if not serial:
        return None
    return RepairTicket.objects.filter(entity=entity, serial_number=serial, state=T.DELIVERED,
                                       warranty_until__gte=timezone.localdate()).order_by("-warranty_until").first()


@transaction.atomic
def receive(*, customer, device_type: str, brand: str, reported_issue: str, model: str = "",
            serial_number: str = "", accessories: str = "", condition_notes: str = "", actor=None) -> RepairTicket:
    t = RepairTicket(entity=customer.entity, customer=customer, device_type=device_type, brand=brand, model=model,
                     serial_number=serial_number, reported_issue=reported_issue, accessories=accessories,
                     condition_notes=condition_notes, received_at=timezone.now(), created_by=actor,
                     under_warranty_of=warranty_source(customer.entity, serial_number))
    assign_number(t, name="repair.ticket", pattern=get_setting("repair_shop", "numbering.ticket_pattern",
                                                               entity=customer.entity))
    t.save()
    emit("repair.received", t, warranty=bool(t.under_warranty_of_id))
    return t


@transaction.atomic
def diagnose(t: RepairTicket, *, diagnosis: str, labour=0, parts: list[dict] = (), actor=None) -> RepairTicket:
    transition(t, T.DIAGNOSED, allowed={T.RECEIVED}, action="diagnose")
    t.diagnosis, t.labour = diagnosis, D(labour)
    for p in parts:
        product = p["product"]
        PartLine.objects.create(entity=t.entity, ticket=t, product=product, quantity=D(p.get("quantity", 1)),
                                unit_price=D(p.get("unit_price", product.sale_price)))
    t.save()
    return t


def quote_total(t: RepairTicket):
    return t.labour + sum((p.quantity * p.unit_price for p in t.parts.all()), D(0))


@transaction.atomic
def approve(t: RepairTicket, *, actor=None) -> RepairTicket:
    transition(t, T.APPROVED, allowed={T.DIAGNOSED}, action="approve")
    t.save()
    emit("repair.quote_approved", t, total=str(quote_total(t)))
    return t


@transaction.atomic
def refuse(t: RepairTicket, *, actor=None) -> RepairTicket:
    transition(t, T.REFUSED, allowed={T.DIAGNOSED}, action="refuse")
    t.save()
    return t


@transaction.atomic
def repair(t: RepairTicket, *, success: bool = True, actor=None) -> RepairTicket:
    transition(t, T.REPAIRED if success else T.UNREPAIRABLE, allowed={T.APPROVED}, action="repair")
    if success:
        for p in t.parts.filter(consumed=False).select_related("product"):
            stock.move(entity=t.entity, product=p.product, quantity=p.quantity, kind="issue",
                       reference=f"repair:{t.number}", actor=actor)
            p.consumed = True
            p.save(update_fields=["consumed", "updated_at"])
    t.save()
    return t


@transaction.atomic
def deliver(t: RepairTicket, *, amount_paid=0, actor=None) -> RepairTicket:
    previous = t.state
    transition(t, T.DELIVERED, allowed={T.REPAIRED, T.REFUSED, T.UNREPAIRABLE}, action="deliver")
    free = t.under_warranty_of_id is not None
    if previous == T.REPAIRED:
        lines = [{"label": f"Main d'œuvre — {t.brand} {t.model}", "unit_price": 0 if free else t.labour}]
        lines += [{"product": p.product, "quantity": p.quantity, "unit_price": 0 if free else p.unit_price}
                  for p in t.parts.select_related("product")]
        t.warranty_until = timezone.localdate() + dt.timedelta(
            days=int(get_setting("repair_shop", "warranty.days", entity=t.entity)))
    else:
        fee = D(get_setting("repair_shop", "diagnosis.fee", entity=t.entity))
        lines = [{"label": "Frais de diagnostic", "unit_price": 0 if free else fee}]
    t.invoice = sales.create_invoice(entity=t.entity, customer=t.customer, lines=lines,
                                     origin=f"repair:{t.number}", actor=actor)
    if D(amount_paid) and t.invoice.balance:
        sales.register_payment(t.invoice, amount=min(D(amount_paid), t.invoice.balance), actor=actor)
    t.save()
    emit("repair.delivered", t, warranty=free)
    return t
