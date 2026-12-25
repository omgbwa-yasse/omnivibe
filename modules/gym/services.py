"""Module 58 Salle de sport.

RG01 access is granted to an active card whose holder has an active subscription carrying the access tag
(P01) or is a member in good standing; every attempt is logged with its reason; RG02 anti-passback: a second
entry within P02 minutes is refused; RG03 class booking requires access rights, one booking per person,
beyond capacity → waiting list; RG04 a cancellation promotes the first waiting booking.
"""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.utils import timezone

from modules.memberships import services as memberships
from modules.memberships.models import Member
from modules.subscriptions import services as subscriptions
from omni.core.settings import get_setting
from omni.sector import RuleError, emit

from .models import AccessCard, AccessLog, ClassBooking, GymClass


def has_rights(contact, entity) -> tuple[bool, str]:
    tag = get_setting("gym", "access.tag", entity=entity)
    if subscriptions.active_for(contact, tag):
        return True, "abonnement"
    m = Member.objects.filter(entity=entity, contact=contact).first()
    if m and memberships.is_in_good_standing(m):
        return True, "adhésion"
    return False, "aucun abonnement ou adhésion valide"


@transaction.atomic
def check_access(*, entity, card_code: str, actor=None) -> AccessLog:
    card = AccessCard.objects.filter(entity=entity, code=card_code).select_related("contact").first()
    now = timezone.now()
    if card is None or not card.is_active:
        granted, reason, contact = False, "carte inconnue ou désactivée", None
    else:
        contact = card.contact
        granted, reason = has_rights(contact, entity)
        window = int(get_setting("gym", "access.antipassback_minutes", entity=entity))
        if granted and window and AccessLog.objects.filter(contact=contact, granted=True,
                                                           at__gte=now - dt.timedelta(minutes=window)).exists():
            granted, reason = False, "anti-retour (entrée récente)"
    log = AccessLog.objects.create(entity=entity, card_code=card_code, contact=contact, at=now, granted=granted,
                                   reason=reason)
    emit("gym.access_granted" if granted else "gym.access_denied", log, reason=reason)
    return log


@transaction.atomic
def book_class(*, gym_class: GymClass, contact, actor=None) -> ClassBooking:
    gc = GymClass.objects.select_for_update().get(pk=gym_class.pk)
    if gc.cancelled or gc.start < timezone.now():
        raise RuleError("RG03", "Cours annulé ou passé.")
    ok, why = has_rights(contact, gc.entity)
    if not ok:
        raise RuleError("RG03", f"Accès refusé : {why}.")
    if gc.bookings.filter(contact=contact).exclude(state="cancelled").exists():
        raise RuleError("RG03", "Déjà inscrit à ce cours.")
    booked = gc.bookings.filter(state="booked").count()
    b = ClassBooking.objects.create(entity=gc.entity, gym_class=gc, contact=contact,
                                    state="booked" if booked < gc.capacity else "waiting", created_by=actor)
    emit("gym.class_booked", b, state=b.state)
    return b


@transaction.atomic
def cancel_booking(b: ClassBooking, *, actor=None) -> ClassBooking:
    was = b.state
    b.state = "cancelled"
    b.save(update_fields=["state", "updated_at"])
    if was == "booked":
        nxt = b.gym_class.bookings.filter(state="waiting").order_by("created_at").first()
        if nxt:
            nxt.state = "booked"
            nxt.save(update_fields=["state", "updated_at"])
    return b


def attendance_stats(entity, day: dt.date) -> dict:
    logs = AccessLog.objects.filter(entity=entity, at__date=day)
    return {"entries": logs.filter(granted=True).count(), "refused": logs.filter(granted=False).count()}
