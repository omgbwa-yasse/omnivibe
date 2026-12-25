"""Module 112 Parc de loisirs.

RG01 tickets are sold at the till (20) for a date, each with a unique code; RG02 park entry: a ticket valid
that day with entries left, or an access card whose holder has a subscription carrying tag P01 (annual pass);
every attempt is logged; RG03 an attraction's virtual queue gives the first slot (from now, by cycle) that
still has room (capacity per cycle), one active entry per code and attraction; RG04 the height limit is
checked at joining; RG05 estimated wait = slot − now.
"""
from __future__ import annotations

import datetime as dt
import secrets

from django.db import transaction
from django.utils import timezone

from modules.contacts.models import Contact
from modules.pos import services as pos
from modules.subscriptions import services as subscriptions
from omni.core.settings import get_setting
from omni.sector import RuleError, emit

from .models import Attraction, EntryLog, ParkTicket, QueueEntry


@transaction.atomic
def sell(*, session, items: list[dict], payments: list[dict], valid_on: dt.date | None = None, customer=None,
         actor=None) -> list[ParkTicket]:
    """`items` = [{ticket_type, quantity}]."""
    valid_on = valid_on or timezone.localdate()
    order = pos.checkout(session, payments=payments, customer=customer, origin="park", actor=actor,
                         lines=[{"product": i["ticket_type"].product, "quantity": i.get("quantity", 1)}
                                for i in items])
    tickets = [ParkTicket.objects.create(entity=session.entity, ticket_type=i["ticket_type"], valid_on=valid_on,
                                         code=secrets.token_hex(6).upper(), pos_order=order, created_by=actor)
               for i in items for _ in range(int(i.get("quantity", 1)))]
    emit("park.ticket_sold", order, count=len(tickets))
    return tickets


@transaction.atomic
def enter(*, entity, code: str, pass_holder: Contact | None = None, actor=None) -> EntryLog:
    now, code = timezone.now(), code.strip().upper()
    t = ParkTicket.objects.select_for_update().filter(entity=entity, code=code).select_related("ticket_type").first()
    if t is not None:
        if t.valid_on != timezone.localdate():
            granted, reason = False, f"billet valable le {t.valid_on:%d/%m/%Y}"
        elif t.entries_used >= t.ticket_type.entries:
            granted, reason = False, "billet déjà utilisé"
        else:
            t.entries_used += 1
            t.save(update_fields=["entries_used", "updated_at"])
            granted, reason = True, "billet"
    elif pass_holder is not None:
        tag = get_setting("leisure_park", "access.pass_tag", entity=entity)
        granted = subscriptions.active_for(pass_holder, tag) is not None
        reason = "pass annuel" if granted else "pass annuel expiré"
    else:
        granted, reason = False, "code inconnu"
    log = EntryLog.objects.create(entity=entity, code=code, at=now, granted=granted, reason=reason)
    if granted:
        emit("park.entry", log, reason=reason)
    return log


@transaction.atomic
def join_queue(*, attraction: Attraction, ticket_code: str, party_size: int = 1, height_cm: int | None = None,
               actor=None) -> QueueEntry:
    a = Attraction.objects.select_for_update().get(pk=attraction.pk)
    if not a.is_open:
        raise RuleError("RG03", "Attraction fermée.")
    if a.min_height_cm and (height_cm is None or height_cm < a.min_height_cm):
        raise RuleError("RG04", f"Taille minimale : {a.min_height_cm} cm.")
    if a.queue.filter(ticket_code=ticket_code, state__in=["waiting", "called"]).exists():
        raise RuleError("RG03", "Déjà dans la file de cette attraction.")
    if party_size > a.capacity_per_cycle:
        raise RuleError("RG03", "Groupe plus grand que la capacité d'un cycle.")
    cycle = dt.timedelta(minutes=a.cycle_minutes)
    slot = timezone.now().replace(second=0, microsecond=0)
    while True:
        used = sum(q.party_size for q in a.queue.filter(slot=slot, state__in=["waiting", "called", "boarded"]))
        if used + party_size <= a.capacity_per_cycle:
            break
        slot += cycle
    return QueueEntry.objects.create(entity=a.entity, attraction=a, ticket_code=ticket_code, party_size=party_size,
                                     slot=slot, created_by=actor)


def call_due(attraction: Attraction) -> int:
    n = 0
    for q in attraction.queue.filter(state="waiting", slot__lte=timezone.now()):
        q.state = "called"
        q.save(update_fields=["state", "updated_at"])
        emit("park.queue_called", q)
        n += 1
    return n


def wait_minutes(q: QueueEntry) -> int:
    return max(0, int((q.slot - timezone.now()).total_seconds() // 60))
