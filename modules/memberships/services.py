"""Module 79 Adhésions. Public interface: join(...), pay_dues(member, ...), is_in_good_standing(member, on=).

RG01 one membership per contact and entity; RG02 the category's age limits are checked at joining;
RG03 dues extend `paid_until` by the category period from the later of today and the current end;
RG04 a member is in good standing while paid_until + grace (P02) is not past; lapse_overdue() lapses the others.
"""
from __future__ import annotations

import datetime as dt

from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import D, RuleError, assign_number, emit

from .models import Dues, Member, MembershipCategory


def age_on(birth: dt.date, on: dt.date) -> int:
    return on.year - birth.year - ((on.month, on.day) < (birth.month, birth.day))


@transaction.atomic
def join(*, contact, category: MembershipCategory, birth_date=None, actor=None, pay: bool = False) -> Member:
    if Member.objects.filter(entity=category.entity, contact=contact).exists():
        raise RuleError("RG01", "Ce contact est déjà adhérent.")
    today = timezone.localdate()
    if birth_date and (category.min_age or category.max_age):
        age = age_on(birth_date, today)
        if (category.min_age and age < category.min_age) or (category.max_age and age > category.max_age):
            raise RuleError("RG02", f"Âge ({age} ans) hors des limites de la catégorie.", "birth_date")
    m = Member(entity=category.entity, contact=contact, category=category, birth_date=birth_date,
               joined_on=today, created_by=actor)
    assign_number(m, name="memberships.member",
                  pattern=get_setting("memberships", "numbering.member_pattern", entity=category.entity),
                  reset="never")
    m.save()
    emit("member.joined", m)
    if pay:
        pay_dues(m, actor=actor)
    return m


@transaction.atomic
def pay_dues(m: Member, *, amount=None, method: str = "cash", actor=None) -> Member:
    today = timezone.localdate()
    start = max(today, (m.paid_until or today - dt.timedelta(days=1)) + dt.timedelta(days=1))
    end = start + relativedelta(months=m.category.period_months) - dt.timedelta(days=1)
    Dues.objects.create(entity=m.entity, member=m, period_start=start, period_end=end, paid_on=today,
                        amount=D(amount if amount is not None else m.category.dues_amount), method=method,
                        created_by=actor)
    m.paid_until, m.state = end, Member.State.ACTIVE
    m.save()
    emit("member.dues_paid", m, paid_until=end.isoformat())
    return m


def is_in_good_standing(m: Member, on: dt.date | None = None) -> bool:
    on = on or timezone.localdate()
    if m.state not in (Member.State.ACTIVE,) or not m.paid_until:
        return False
    grace = int(get_setting("memberships", "dues.grace_days", entity=m.entity_id))
    return on <= m.paid_until + dt.timedelta(days=grace)


@transaction.atomic
def lapse_overdue(entity) -> int:
    n = 0
    for m in Member.objects.filter(entity=entity, state=Member.State.ACTIVE):
        if not is_in_good_standing(m):
            m.state = Member.State.LAPSED
            m.save(update_fields=["state", "updated_at"])
            emit("member.lapsed", m)
            n += 1
    return n
