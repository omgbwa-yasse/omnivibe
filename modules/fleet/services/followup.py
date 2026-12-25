"""F13 — daily reminders: documents (N01, N02), licences (N08), maintenance (N03). Once a day per object."""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from .. import events
from .. import settings as conf
from ..models import Driver, Service, Vehicle
from ..selectors import documents_in_force, service_due
from .usage import managers

SYSTEM = type("System", (), {"pk": None, "is_authenticated": False})()


def _once(obj, today: dt.date) -> bool:
    if obj.last_reminder == today:
        return False
    obj.last_reminder = today
    obj.save(update_fields=["last_reminder"])
    return True


@transaction.atomic
def daily(today: dt.date | None = None) -> dict:
    today = today or timezone.localdate()
    out = {"expiring": 0, "expired": 0, "licences": 0, "services": 0}
    cache: dict[int, list[int]] = {}

    def to(entity_id: int, extra: list[int] = ()) -> list[int]:
        if entity_id not in cache:
            cache[entity_id] = managers(entity_id)
        return sorted({*cache[entity_id], *extra})

    for v in Vehicle.objects.exclude(status=Vehicle.Status.RETIRED).select_related("type"):
        days = conf.reminder_days(v.entity_id)
        for d in documents_in_force(v).values():
            if not d.expires_on:
                continue
            left = (d.expires_on - today).days
            if left == -1 and _once(d, today):
                events.emit(events.DOCUMENT_EXPIRED, **events.payload(
                    d, SYSTEM, f"/fleet/vehicles/{v.pk}", recipient_ids=to(v.entity_id),
                    title=_("%(p)s: %(t)s expired on %(d)s") % {"p": v.plate, "t": d.type.label(),
                                                                 "d": d.expires_on.isoformat()}))
                out["expired"] += 1
            elif left in days and _once(d, today):
                events.emit(events.DOCUMENT_EXPIRING, **events.payload(
                    d, SYSTEM, f"/fleet/vehicles/{v.pk}", recipient_ids=to(v.entity_id),
                    title=_("%(p)s: %(t)s expires in %(k)s day(s)") % {"p": v.plate, "t": d.type.label(),
                                                                         "k": left}))
                out["expiring"] += 1
    for drv in Driver.objects.filter(is_active=True, licence_expires_on__isnull=False).select_related("user"):
        left = (drv.licence_expires_on - today).days
        if (left in conf.reminder_days(drv.entity_id) or left == -1) and _once(drv, today):
            events.emit(events.LICENCE_EXPIRING, **events.payload(
                drv, SYSTEM, "/fleet/vehicles", recipient_ids=to(drv.entity_id, [drv.user_id]),
                title=_("Driving licence of %(n)s: expiry on %(d)s") % {"n": drv.name,
                                                                         "d": drv.licence_expires_on.isoformat()}))
            out["licences"] += 1
    for s in Service.objects.filter(is_active=True).select_related("vehicle"):
        if service_due(s, today) and _once(s, today):
            events.emit(events.SERVICE_DUE, **events.payload(
                s, SYSTEM, f"/fleet/vehicles/{s.vehicle_id}", recipient_ids=to(s.entity_id),
                title=_("%(p)s: %(l)s is due") % {"p": s.vehicle.plate, "l": s.label}))
            out["services"] += 1
    from .addons import purge_positions
    out["positions_purged"] = purge_positions(today)   # P11, add-on fleet_gps
    return out
