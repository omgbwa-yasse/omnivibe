"""N04 (work order overdue) and N05 (warranty expiring) — daily job, no stored state: an order is reported the first
day it is late then once a week; a warranty exactly 30 days before it ends."""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from .. import events
from .. import permissions as perms
from ..models import Equipment, WorkOrder
from .work import _managers

WARRANTY_NOTICE_DAYS = 30


@transaction.atomic
def daily(today: dt.date | None = None, entity_id: int | None = None) -> dict:
    today = today or timezone.localdate()
    out = {"overdue": 0, "warranty": 0}
    cache: dict[int, list[int]] = {}

    def managers(eid: int) -> list[int]:
        if eid not in cache:
            cache[eid] = _managers(eid, perms.PLAN)
        return cache[eid]

    orders = WorkOrder.objects.filter(status__in=WorkOrder.OPEN, due_on__lt=today)
    equipment = Equipment.objects.filter(warranty_until=today + dt.timedelta(days=WARRANTY_NOTICE_DAYS))
    if entity_id is not None:
        orders, equipment = orders.filter(entity_id=entity_id), equipment.filter(entity_id=entity_id)
    for wo in orders:
        late = (today - wo.due_on).days
        if late != 1 and late % 7:
            continue
        to = sorted({*managers(wo.entity_id), *([wo.technician_id] if wo.technician_id else [])})
        events.emit(events.WO_OVERDUE, **events.wo_payload(
            wo, None, late_days=late, recipient_ids=to,
            title=_("Work order %(n)s is %(d)s day(s) late") % {"n": wo.number, "d": late}))
        out["overdue"] += 1
    for eq in equipment:
        events.emit(events.WARRANTY_EXPIRING, id=str(eq.pk), entity_id=eq.entity_id, actor_id=None,
                    link=f"/maintenance/equipment/{eq.pk}", recipient_ids=managers(eq.entity_id),
                    title=_("Warranty of %(c)s %(n)s ends on %(d)s") % {
                        "c": eq.code, "n": eq.name, "d": eq.warranty_until.strftime("%d/%m/%Y")})
        out["warranty"] += 1
    return out
