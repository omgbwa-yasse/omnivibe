"""Module 75 Abonnements. Public interface: subscribe, renew, cancel, is_active(contact, tag, on=).

RG01 a plan with trial days starts in trial (no invoice); RG02 each paid period issues a sales invoice;
RG03 renew_due() renews auto-renew subscriptions whose period ended, otherwise suspends them;
RG04 a cancelled subscription keeps its access until the end of the paid period.
"""
from __future__ import annotations

import datetime as dt

from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.utils import timezone

from modules.sales import services as sales
from omni.sector import RuleError, emit, transition

from .models import Plan, Subscription

S = Subscription.State


def _period_end(start: dt.date, months: int) -> dt.date:
    return start + relativedelta(months=months) - dt.timedelta(days=1)


def _bill(sub: Subscription, actor=None):
    sub.last_invoice = sales.create_invoice(
        entity=sub.entity, customer=sub.contact, origin=f"subscription:{sub.pk}", actor=actor,
        lines=[{"label": f"{sub.plan.name} — jusqu'au {sub.current_period_end:%d/%m/%Y}",
                "unit_price": sub.plan.price}])


@transaction.atomic
def subscribe(*, contact, plan: Plan, start: dt.date | None = None, actor=None) -> Subscription:
    start = start or timezone.localdate()
    if plan.trial_days:
        sub = Subscription.objects.create(entity=plan.entity, contact=contact, plan=plan, start_date=start,
                                          current_period_end=start + dt.timedelta(days=plan.trial_days - 1),
                                          state=S.TRIAL, created_by=actor)
    else:
        sub = Subscription.objects.create(entity=plan.entity, contact=contact, plan=plan, start_date=start,
                                          current_period_end=_period_end(start, plan.period_months),
                                          created_by=actor)
        _bill(sub, actor)
        sub.save()
    emit("subscription.started", sub)
    return sub


@transaction.atomic
def renew(sub: Subscription, *, actor=None) -> Subscription:
    transition(sub, S.ACTIVE, allowed={S.TRIAL, S.ACTIVE, S.SUSPENDED}, action="renew")
    start = max(sub.current_period_end + dt.timedelta(days=1), timezone.localdate()) \
        if sub.state != S.ACTIVE else sub.current_period_end + dt.timedelta(days=1)
    sub.current_period_end = _period_end(start, sub.plan.period_months)
    _bill(sub, actor)
    sub.save()
    emit("subscription.renewed", sub)
    return sub


@transaction.atomic
def cancel(sub: Subscription, *, reason: str = "", actor=None) -> Subscription:
    transition(sub, S.CANCELLED, allowed={S.TRIAL, S.ACTIVE, S.SUSPENDED}, action="cancel")
    sub.cancelled_on, sub.cancel_reason, sub.auto_renew = timezone.localdate(), reason, False
    sub.save()
    emit("subscription.cancelled", sub)
    return sub


def is_active(sub: Subscription, on: dt.date | None = None) -> bool:
    on = on or timezone.localdate()
    if sub.state == S.SUSPENDED:
        return False
    return sub.start_date <= on <= sub.current_period_end      # RG04 also for cancelled ones


def active_for(contact, tag: str | None = None, on: dt.date | None = None) -> Subscription | None:
    for sub in Subscription.objects.filter(contact=contact).select_related("plan").order_by("-current_period_end"):
        if is_active(sub, on) and (tag is None or tag in (sub.plan.access_tags or [])):
            return sub
    return None


@transaction.atomic
def renew_due(entity) -> dict:
    renewed = suspended = 0
    for sub in Subscription.objects.filter(entity=entity, state__in=[S.TRIAL, S.ACTIVE],
                                           current_period_end__lt=timezone.localdate()):
        if sub.auto_renew:
            renew(sub)
            renewed += 1
        else:
            sub.state = S.SUSPENDED
            sub.save(update_fields=["state", "updated_at"])
            suspended += 1
    return {"renewed": renewed, "suspended": suspended}


def ensure_active(sub: Subscription) -> None:
    if not is_active(sub):
        raise RuleError("RG04", "Abonnement inactif.")
