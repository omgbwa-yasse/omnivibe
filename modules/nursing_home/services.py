"""Rules of module 107 (RG01–RG05)."""
from __future__ import annotations

import calendar
import datetime as dt
from decimal import Decimal

from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import bill, require

from .models import Administration, MedicationOrder, MonthlyBill, Resident, Room

M = "nursing_home"


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def validate_resident(r: Resident) -> None:
    """RG01 room capacity; RG02 dependency level 1–6."""
    require(1 <= r.dependency <= 6, "RG02", _("The dependency level is between 1 and 6."), "dependency")
    if not r.pk or Resident.objects.filter(pk=r.pk).exclude(room_id=r.room_id).exists():
        room = Room.objects.get(pk=r.room_id)
        busy = room.residents.exclude(status="left").exclude(pk=r.pk).count()
        require(busy < room.capacity, "RG01", _("This room is full."), "room")


def validate_order(o: MedicationOrder) -> None:
    require(o.resident.status != "left", "RG03", _("This resident has left."))
    require(not o.end_on or o.end_on >= o.start_on, "RG03", _("The end date is before the start."), "end_on")
    for t in [x.strip() for x in o.times.split(",") if x.strip()]:
        try:
            dt.time.fromisoformat(t)
        except ValueError:
            require(False, "RG03", _("Invalid time: %(t)s.") % {"t": t}, "times")


def validate_administration(a: Administration) -> None:
    """RG04 a dose is recorded only within the order period; a refusal or miss needs a note."""
    o = a.order
    day = timezone.localtime(a.planned_at).date() if timezone.is_aware(a.planned_at) else a.planned_at.date()
    require(o.start_on <= day and (o.end_on is None or day <= o.end_on), "RG04",
            _("This medicine is not prescribed on that day."), "planned_at")
    require(a.outcome == "given" or a.note.strip(), "RG04", _("Explain why the dose was not given."), "note")


def effect_leave(r: Resident, actor, data) -> None:
    r.left_on = timezone.localdate()
    MedicationOrder.objects.filter(resident=r, end_on__isnull=True).update(end_on=r.left_on)


def bill_month(r: Resident, actor=None, data=None) -> MonthlyBill:
    """RG05 one bill per resident and month to the payer: accommodation + care, prorated on the days of stay
    (arrival and departure); temporary hospital stays are billed as present."""
    data = data or {}
    month = dt.date.fromisoformat(data.get("month") or timezone.localdate().replace(day=1).isoformat()).replace(day=1)
    require(not MonthlyBill.objects.filter(resident=r, month=month).exists(), "RG05",
            _("This month is already billed."))
    days = calendar.monthrange(month.year, month.month)[1]
    start = max(month, r.admitted_on)
    end = min(month.replace(day=days), r.left_on or month.replace(day=days))
    require(start <= end, "RG05", _("The resident was not present this month."))
    present = (end - start).days + 1
    ratio = Decimal(present) / Decimal(days)
    lines = [{"label": _("Accommodation %(m)s — room %(r)s") % {"m": month.strftime("%m/%Y"), "r": r.room},
              "quantity": 1, "unit_price": (r.room.monthly_rate * ratio).quantize(Decimal("0.01")),
              "tax_rate": _p("invoice.tax_rate", r.entity_id)}]
    if r.care_fee:
        lines.append({"label": _("Care %(m)s (GIR %(g)s)") % {"m": month.strftime("%m/%Y"), "g": r.dependency},
                      "quantity": 1, "unit_price": (r.care_fee * ratio).quantize(Decimal("0.01")),
                      "tax_rate": _p("invoice.tax_rate", r.entity_id)})
    inv = bill(entity_id=r.entity_id, customer=r.payer, actor=actor, origin=f"{M}.resident:{r.pk}:{month}",
               lines=lines)
    return MonthlyBill.objects.create(entity_id=r.entity_id, resident=r, month=month, invoice=inv,
                                      amount=sum((ln["unit_price"] for ln in lines), Decimal("0")))


def doses_due(*, entity_id: int, day: dt.date | None = None) -> list[dict]:
    """R01 round sheet: doses planned for the day and not yet recorded ."""
    day = day or timezone.localdate()
    out = []
    orders = MedicationOrder.objects.filter(entity_id=entity_id, start_on__lte=day, resident__status="active") \
        .exclude(end_on__lt=day).select_related("resident__contact")
    for o in orders:
        done = {timezone.localtime(a.planned_at).time().strftime("%H:%M") for a in
                o.administrations.filter(planned_at__date=day)}
        for t in [x.strip() for x in o.times.split(",") if x.strip()]:
            if t[:5] not in done:
                out.append({"resident": str(o.resident), "medicine": o.medicine, "dose": o.dose, "time": t[:5]})
    return sorted(out, key=lambda x: x["time"])
