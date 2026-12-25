"""Reads of module 36: visibility, allowed actions, compliance (RG03, RG04), reports R01–R04."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db.models import Count, F, Q, QuerySet, Sum
from django.utils import timezone

from omni.core.permissions import filter_queryset, has_perm

from . import permissions as perms
from .models import (
    Delivery,
    DocumentType,
    Driver,
    Expense,
    FuelEntry,
    Incident,
    Round,
    Service,
    Vehicle,
    VehicleDocument,
)

STAFF = (perms.VIEW, perms.DISPATCH, perms.MANAGE, perms.ADMIN, perms.REPORT)


def _any(user, codes, entity_id: int, unit_id=None) -> bool:
    return any(has_perm(user, c, entity_id=entity_id, unit_id=unit_id) for c in codes)


def is_manager(user, entity_id: int) -> bool:
    return _any(user, (perms.MANAGE, perms.ADMIN), entity_id)


def is_dispatcher(user, entity_id: int) -> bool:
    return _any(user, (perms.DISPATCH, perms.MANAGE, perms.ADMIN), entity_id)


def _staff(qs: QuerySet, user, unit_field: str | None = None) -> QuerySet:
    out = qs.none()
    for code in STAFF:
        out = out | filter_queryset(qs, user, code, unit_field=unit_field)
    return out


def visible_vehicles(user) -> QuerySet[Vehicle]:
    qs = Vehicle.objects.select_related("type", "unit", "default_driver__user")
    return qs.filter(pk__in=_staff(Vehicle.objects.all(), user, "unit_id").values("pk"))


def visible_drivers(user) -> QuerySet[Driver]:
    qs = Driver.objects.select_related("user")
    return qs.filter(Q(pk__in=_staff(Driver.objects.all(), user).values("pk")) | Q(user_id=user.pk))


def visible_rounds(user) -> QuerySet[Round]:
    """Staff see the entity's rounds; a driver sees their own (F11)."""
    qs = Round.objects.select_related("vehicle__type", "driver__user")
    return qs.filter(Q(pk__in=_staff(Round.objects.all(), user).values("pk")) | Q(driver__user_id=user.pk))


def visible_deliveries(user) -> QuerySet[Delivery]:
    qs = Delivery.objects.select_related("zone", "round__driver__user", "round__vehicle")
    return qs.filter(Q(pk__in=_staff(Delivery.objects.all(), user).values("pk")) |
                     Q(round__driver__user_id=user.pk))


def driver_of(user, entity_id: int) -> Driver | None:
    return Driver.objects.filter(entity_id=entity_id, user_id=user.pk, is_active=True).first()


def round_today(user, vehicle: Vehicle, on: dt.date | None = None) -> Round | None:
    """The active round of `user` with `vehicle` on that date (a driver records fuel and incidents for it)."""
    return Round.objects.filter(vehicle=vehicle, driver__user_id=user.pk, date=on or timezone.localdate(),
                                status__in=Round.ACTIVE).first()


# ── Compliance ──────────────────────────────────────────────────────────────────────────────
def documents_in_force(vehicle: Vehicle) -> dict[int, VehicleDocument]:
    """Latest document of each type (by expiry, then issue)."""
    out: dict[int, VehicleDocument] = {}
    for d in vehicle.documents.select_related("type").order_by("type_id", F("expires_on").desc(nulls_first=True),
                                                               "-issued_on", "-created_at"):
        out.setdefault(d.type_id, d)
    return out


def document_problems(vehicle: Vehicle, on: dt.date) -> list[str]:
    """RG03 — labels of mandatory documents missing or expired on `on`."""
    current = documents_in_force(vehicle)
    out = []
    for t in DocumentType.objects.filter(entity_id=vehicle.entity_id, mandatory=True, is_active=True):
        d = current.get(t.id)
        if d is None or (d.expires_on and d.expires_on < on):
            out.append(t.label())
    return out


def licence_ok(driver: Driver, vehicle: Vehicle, on: dt.date) -> bool:
    """RG04 — licence valid on `on` and of the category the vehicle type requires."""
    if driver.licence_expires_on and driver.licence_expires_on < on:
        return False
    need = (vehicle.type.licence_category or "").upper()
    return not need or need in {str(c).upper() for c in driver.licence_categories}


def load(round_: Round) -> tuple[Decimal, Decimal]:
    agg = round_.deliveries.exclude(status=Delivery.Status.CANCELLED).aggregate(w=Sum("weight_kg"), v=Sum("volume_m3"))
    return agg["w"] or Decimal(0), agg["v"] or Decimal(0)


def capacity(vehicle: Vehicle) -> tuple[int | None, Decimal | None]:
    return (vehicle.capacity_kg or vehicle.type.capacity_kg,
            vehicle.capacity_m3 if vehicle.capacity_m3 is not None else vehicle.type.capacity_m3)


# ── Allowed actions ─────────────────────────────────────────────────────────────────────────
def vehicle_actions(user, v: Vehicle) -> list[str]:
    if not is_manager(user, v.entity_id):
        return ["fuel", "incident", "reading"] if round_today(user, v) else []
    if v.status == Vehicle.Status.RETIRED:
        return []
    out = ["update", "document", "service", "reading", "fuel", "expense", "incident", "retire"]
    out.append("unavailable" if v.status == Vehicle.Status.AVAILABLE else "available")
    return out


def round_actions(user, r: Round) -> list[str]:
    dispatcher = is_dispatcher(user, r.entity_id)
    driver = r.driver.user_id == user.pk
    out = []
    if r.status == Round.Status.PLANNED:
        if dispatcher:
            out += ["add", "remove", "reorder", "cancel"]
        if dispatcher or driver:
            out.append("start")
    elif r.status == Round.Status.IN_PROGRESS and (dispatcher or driver):
        out.append("complete")
    return out


def delivery_actions(user, d: Delivery) -> list[str]:
    dispatcher = is_dispatcher(user, d.entity_id)
    driver = bool(d.round_id) and d.round.driver.user_id == user.pk
    out = []
    if dispatcher and d.status in Delivery.EDITABLE:
        out += ["update", "cancel"]
    if d.status == Delivery.Status.OUT and (dispatcher or driver):
        out += ["deliver", "fail"]
    if dispatcher and d.status == Delivery.Status.FAILED:
        out.append("reschedule")
    if dispatcher or driver:
        out.append("note")
    return out


# ── Reports ─────────────────────────────────────────────────────────────────────────────────
def _km(vehicle_id, start: dt.date, end: dt.date) -> int:
    from .models import OdometerReading
    qs = OdometerReading.objects.filter(vehicle_id=vehicle_id, at__date__gte=start, at__date__lte=end)
    kms = list(qs.values_list("km", flat=True))
    return (max(kms) - min(kms)) if len(kms) > 1 else 0


def report_costs(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R01 — costs per vehicle over the period."""
    rows, totals = [], {"fuel": Decimal(0), "expenses": Decimal(0), "incidents": Decimal(0), "km": 0}
    for v in Vehicle.objects.filter(entity_id=entity_id).exclude(status=Vehicle.Status.RETIRED, retired_on__lt=start):
        fuel = FuelEntry.objects.filter(vehicle=v, on__gte=start, on__lte=end)
        f = fuel.aggregate(a=Sum("amount"), l=Sum("litres"))
        exp = Expense.objects.filter(vehicle=v, on__gte=start, on__lte=end).aggregate(a=Sum("amount"))["a"] or 0
        inc = Incident.objects.filter(vehicle=v, at__date__gte=start, at__date__lte=end).aggregate(
            a=Sum("cost"))["a"] or 0
        km = _km(v.pk, start, end)
        total = (f["a"] or 0) + exp + inc
        cons = [c for c in fuel.exclude(consumption=None).values_list("consumption", flat=True)]
        rows.append({"vehicle_id": str(v.pk), "plate": v.plate, "fuel": f["a"] or Decimal(0), "litres": f["l"] or 0,
                     "expenses": exp, "incidents": inc, "km": km, "total": total,
                     "cost_per_km": round(total / km, 2) if km else None,
                     "consumption": round(sum(cons) / len(cons), 1) if cons else None})
        totals["fuel"] += f["a"] or 0
        totals["expenses"] += exp
        totals["incidents"] += inc
        totals["km"] += km
    grand = totals["fuel"] + totals["expenses"] + totals["incidents"]
    return {"rows": rows, **totals, "total": grand,
            "cost_per_km": round(grand / totals["km"], 2) if totals["km"] else None}


def report_deliveries(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R02 — deliveries planned in the period."""
    qs = Delivery.objects.filter(entity_id=entity_id, planned_on__gte=start, planned_on__lte=end).exclude(
        status=Delivery.Status.CANCELLED)
    done = qs.filter(status=Delivery.Status.DELIVERED)
    closed = qs.filter(status__in=(Delivery.Status.DELIVERED, Delivery.Status.FAILED)).count()
    on_date = done.filter(delivered_at__date=F("planned_on")).count()
    return {"total": qs.count(), "delivered": done.count(),
            "failed": qs.filter(status=Delivery.Status.FAILED).count(),
            "open": qs.filter(status__in=(*Delivery.EDITABLE, Delivery.Status.OUT)).count(),
            "success_rate": round(100 * done.count() / closed, 1) if closed else 0,
            "on_date_rate": round(100 * on_date / done.count(), 1) if done.count() else 0,
            "by_reason": dict(qs.exclude(failure_reason="").values_list("failure_reason").annotate(n=Count("id"))),
            "by_zone": {k or "": v for k, v in qs.values_list("zone__code").annotate(n=Count("id"))}}


def report_compliance(entity_id: int, today: dt.date | None = None, horizon: int = 30) -> dict:
    """R03 — what blocks or will soon block a vehicle or a driver."""
    today = today or timezone.localdate()
    soon = today + dt.timedelta(days=horizon)
    docs_expired, docs_soon = [], []
    for v in Vehicle.objects.filter(entity_id=entity_id).exclude(status=Vehicle.Status.RETIRED):
        for p in document_problems(v, today):
            docs_expired.append({"vehicle_id": str(v.pk), "plate": v.plate, "document": p})
        for d in documents_in_force(v).values():
            if d.expires_on and today <= d.expires_on <= soon:
                docs_soon.append({"vehicle_id": str(v.pk), "plate": v.plate, "document": d.type.label(),
                                  "expires_on": d.expires_on})
    licences = [{"driver_id": str(d.pk), "name": d.name, "expires_on": d.licence_expires_on}
                for d in Driver.objects.filter(entity_id=entity_id, is_active=True, licence_expires_on__lte=soon)
                .select_related("user")]
    services = [{"vehicle_id": str(s.vehicle_id), "plate": s.vehicle.plate, "label": s.label,
                 "next_due_on": s.next_due_on, "next_due_km": s.next_due_km, "odometer": s.vehicle.odometer}
                for s in Service.objects.filter(entity_id=entity_id, is_active=True).select_related("vehicle")
                if service_due(s, today)]
    return {"documents_expired": docs_expired, "documents_soon": docs_soon, "licences": licences,
            "services_due": services}


def service_due(s: Service, today: dt.date, km_margin: int | None = None, day_margin: int | None = None) -> bool:
    """RG11 — due when the km or the date comes within the margins P06 / P07."""
    from . import settings as conf
    km_margin = conf.service_reminder_km(s.entity_id) if km_margin is None else km_margin
    day_margin = conf.service_reminder_days(s.entity_id) if day_margin is None else day_margin
    by_km = s.next_due_km is not None and s.vehicle.odometer >= s.next_due_km - km_margin
    by_date = s.next_due_on is not None and s.next_due_on <= today + dt.timedelta(days=day_margin)
    return by_km or by_date


def report_rounds(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R04."""
    qs = Round.objects.filter(entity_id=entity_id, date__gte=start, date__lte=end,
                              status=Round.Status.COMPLETED)
    km = sum((r.end_km or 0) - (r.start_km or 0) for r in qs)
    n = qs.count()
    deliveries = Delivery.objects.filter(round__in=qs).count()
    return {"completed": n, "km": km, "deliveries": deliveries,
            "per_round": round(deliveries / n, 1) if n else 0, "km_per_round": round(km / n, 1) if n else 0}
