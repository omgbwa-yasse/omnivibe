"""Module 113 Pressing / blanchisserie.

RG01 reception numbers the deposit and tags each item `<number>-<n>`; promised date = now + the longest
turnaround (halved when express); price = service price or express price; RG02 items move received →
washing → ironing → done; the deposit becomes ready (laundry.ready) when every item is done; RG03 pickup only
when ready: invoice (17) the total, the advance and the payment at pickup settle it; RG04 deposits ready for
more than P02 days can be declared abandoned; RG05 claims on an item; accepted ones are credited.
"""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.utils import timezone

from modules.sales import services as sales
from omni.core.settings import get_setting
from omni.sector import ZERO, D, RuleError, assign_number, emit, transition

from .models import Claim, Deposit, DepositItem

STAGES = ["received", "washing", "ironing", "done"]
S = Deposit.State


@transaction.atomic
def receive(*, customer, items: list[dict], express: bool = False, advance=0, actor=None) -> Deposit:
    """`items` = [{service, description?, defects?}]."""
    if not items:
        raise RuleError("RG01", "Aucun article déposé.")
    hours = max(i["service"].turnaround_hours for i in items) / (2 if express else 1)
    now = timezone.now()
    dep = Deposit(entity=customer.entity, customer=customer, received_at=now, express=express,
                  promised_at=now + dt.timedelta(hours=hours), advance=D(advance), created_by=actor)
    assign_number(dep, name="laundry.deposit",
                  pattern=get_setting("laundry", "numbering.deposit_pattern", entity=customer.entity))
    dep.save()
    for n, i in enumerate(items, 1):
        svc = i["service"]
        DepositItem.objects.create(entity=dep.entity, deposit=dep, service=svc, tag=f"{dep.number}-{n}",
                                   description=i.get("description", ""), defects=i.get("defects", ""),
                                   price=svc.express_price if express and svc.express_price else svc.price)
    dep.total = sum((x.price for x in dep.items.all()), ZERO)
    dep.save(update_fields=["total"])
    emit("laundry.received", dep)
    return dep


@transaction.atomic
def advance_item(item: DepositItem, *, actor=None) -> DepositItem:
    i = STAGES.index(item.stage)
    if i == len(STAGES) - 1:
        raise RuleError("RG02", "Article déjà terminé.")
    item.stage = STAGES[i + 1]
    item.save(update_fields=["stage", "updated_at"])
    dep = item.deposit
    if dep.state == S.RECEIVED and not dep.items.exclude(stage="done").exists():
        dep.state = S.READY
        dep.save(update_fields=["state", "updated_at"])
        emit("laundry.ready", dep)
    return item


def find_by_tag(entity, tag: str) -> DepositItem | None:
    return DepositItem.objects.filter(entity=entity, tag=tag).select_related("deposit").first()


@transaction.atomic
def pickup(dep: Deposit, *, amount=0, method: str = "cash", actor=None) -> Deposit:
    transition(dep, S.PICKED_UP, allowed={S.READY}, action="pickup")
    lines = [{"label": f"{x.service.item_type} — {x.get_stage_display()} ({x.tag})", "unit_price": x.price}
             for x in dep.items.select_related("service")]
    dep.invoice = sales.create_invoice(entity=dep.entity, customer=dep.customer, lines=lines,
                                       origin=f"laundry:{dep.number}", actor=actor)
    paid = dep.advance + D(amount)
    if paid > dep.invoice.total:
        raise RuleError("RG03", "Paiement supérieur au montant dû.", "amount")
    if paid:
        sales.register_payment(dep.invoice, amount=paid, method=method, actor=actor)
    dep.save()
    emit("laundry.picked_up", dep)
    return dep


@transaction.atomic
def abandon_overdue(entity) -> int:
    limit = timezone.now() - dt.timedelta(days=int(get_setting("laundry", "pickup.abandon_days", entity=entity)))
    return Deposit.objects.filter(entity=entity, state=S.READY, promised_at__lt=limit).update(state=S.ABANDONED)


@transaction.atomic
def settle_claim(claim: Claim, *, accept: bool, compensation=0, actor=None) -> Claim:
    transition(claim, "accepted" if accept else "refused", allowed={"open"}, action="settle")
    if accept:
        claim.compensation = D(compensation)
        inv = claim.item.deposit.invoice
        if inv and claim.compensation:
            sales.credit_note(inv, amount=min(claim.compensation, inv.total), reason=f"Réclamation {claim.item.tag}",
                              actor=actor)
    claim.save()
    return claim
