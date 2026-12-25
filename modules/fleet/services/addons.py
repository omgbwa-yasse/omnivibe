"""Add-ons of module 36 (docs/01-cadrage.md §6): fleet_gps (positions) and fleet_billing (delivery fees).

Locations of a vehicle are personal data of its driver: kept P11 days, readable by fleet staff only."""
from __future__ import annotations

import datetime as dt
import logging
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import OuterRef, Subquery
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from .. import permissions as perms
from .. import selectors
from ..models import Delivery, Vehicle, VehiclePosition
from ._common import log
from .usage import _user_of

logger = logging.getLogger("omni.fleet")
MAX_POINTS = 500


# ── fleet_gps ───────────────────────────────────────────────────────────────────────────


def _num(value, field: str, low: int, high: int) -> Decimal:
    try:
        v = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValidationError({field: [_("Invalid coordinate.")]}) from None
    if not low <= v <= high:
        raise ValidationError({field: [_("Invalid coordinate.")]})
    return v.quantize(Decimal("0.000001"))


@transaction.atomic
def report_positions(*, actor, vehicle: Vehicle, points: list[dict], source: str = "phone") -> int:
    """Managers, or the driver of the day; a tracker posts in batches (≤ 500 points), never in the future."""
    _user_of(actor, vehicle)
    if source not in VehiclePosition.Source.values:
        raise ValidationError({"source": [_("Unknown source.")]})
    if not points or len(points) > MAX_POINTS:
        raise ValidationError({"points": [_("Send between 1 and %(n)s positions.") % {"n": MAX_POINTS}]})
    now = timezone.now()
    rows = []
    for p in points:
        at = parse_datetime(str(p.get("at") or "")) if p.get("at") else now
        if at is None:
            raise ValidationError({"at": [_("Invalid date and time.")]})
        if timezone.is_naive(at):
            at = timezone.make_aware(at)
        if at > now + dt.timedelta(minutes=5):
            raise ValidationError({"at": [_("A position cannot be in the future.")]})
        speed = p.get("speed_kmh")
        rows.append(VehiclePosition(
            entity_id=vehicle.entity_id, vehicle=vehicle, at=at, source=source, created_by=actor,
            latitude=_num(p.get("latitude"), "latitude", -90, 90),
            longitude=_num(p.get("longitude"), "longitude", -180, 180),
            speed_kmh=Decimal(str(speed)) if speed not in (None, "") else None))
    VehiclePosition.objects.bulk_create(rows)
    return len(rows)


def last_positions(user, entity_id: int) -> list[dict]:
    """Last known position of each visible vehicle (fleet staff only)."""
    ensure_perm(user, perms.VIEW, entity_id=entity_id)
    last = VehiclePosition.objects.filter(vehicle=OuterRef("pk")).order_by("-at")
    qs = (selectors.visible_vehicles(user).filter(entity_id=entity_id)
          .annotate(p_at=Subquery(last.values("at")[:1]), p_lat=Subquery(last.values("latitude")[:1]),
                    p_lng=Subquery(last.values("longitude")[:1]), p_speed=Subquery(last.values("speed_kmh")[:1]))
          .filter(p_at__isnull=False).order_by("plate"))
    return [{"vehicle_id": str(v.pk), "plate": v.plate, "at": v.p_at, "latitude": v.p_lat, "longitude": v.p_lng,
             "speed_kmh": v.p_speed, "status": v.status} for v in qs]


def track_of(user, vehicle: Vehicle, day: dt.date) -> list[dict]:
    ensure_perm(user, perms.VIEW, entity_id=vehicle.entity_id)
    qs = vehicle.positions.filter(at__date=day).order_by("at")
    return [{"at": p.at, "latitude": p.latitude, "longitude": p.longitude, "speed_kmh": p.speed_kmh} for p in qs]


def purge_positions(today: dt.date | None = None) -> int:
    """P11 — positions older than the retention period are deleted (daily job)."""
    today = today or timezone.localdate()
    n = 0
    for eid in VehiclePosition.objects.values_list("entity_id", flat=True).distinct():
        days = int(get_setting("fleet", "gps.retention_days", entity=eid) or 90)
        n += VehiclePosition.objects.filter(entity_id=eid, at__date__lt=today - dt.timedelta(days=days)).delete()[0]
    return n


# ── fleet_billing ───────────────────────────────────────────────────────────────────────


def mode(entity_id: int) -> str:
    return str(get_setting("fleet", "billing.mode", entity=entity_id) or "off")


def fee_of(d: Delivery) -> Decimal:
    """Fee of the delivery: set by hand, else zone fee + fee per kg × weight."""
    if d.fee is not None:
        return d.fee
    z = d.zone
    if z is None:
        return Decimal(0)
    return ((z.fee or Decimal(0)) + (z.fee_per_kg or Decimal(0)) * (d.weight_kg or Decimal(0))).quantize(
        Decimal("0.01"))


def _billable(qs):
    return qs.filter(status=Delivery.Status.DELIVERED, invoice_ref="", contact__isnull=False)


@transaction.atomic
def bill_deliveries(*, actor, entity_id: int, contact_id=None, ids=None) -> list[str]:
    """One invoice per customer for its delivered, not yet billed deliveries with a fee (module 17)."""
    if actor is not None:
        ensure_perm(actor, perms.DISPATCH, entity_id=entity_id)
    if mode(entity_id) == "off":
        raise ValidationError({"billing": [_("Billing of delivery fees is off (fleet settings).")]})
    from omni.vertical import bill
    qs = _billable(Delivery.objects.filter(entity_id=entity_id)).select_related("zone", "contact")
    if contact_id:
        qs = qs.filter(contact_id=contact_id)
    if ids is not None:
        qs = qs.filter(pk__in=ids)
    by_customer: dict = {}
    for d in qs.select_for_update(of=("self",)):
        if fee_of(d) > 0:
            by_customer.setdefault(d.contact, []).append(d)
    numbers = []
    for customer, rows in by_customer.items():
        lines = [{"label": _("Delivery %(n)s — %(a)s") % {"n": d.number, "a": d.address[:80]},
                  "quantity": 1, "unit_price": fee_of(d)} for d in rows]
        inv = bill(entity_id=entity_id, customer=customer, lines=lines, origin=f"fleet:{rows[0].number}",
                   actor=actor)
        ref = inv.number or str(inv.pk)
        for d in rows:
            d.fee, d.invoice_ref = fee_of(d), ref
            d.save(update_fields=["fee", "invoice_ref", "updated_at"])
        log(rows[0], actor, "fleet.deliveries_billed", invoice=ref, count=len(rows))
        numbers.append(ref)
    return numbers


def on_delivered(_event: str, payload: dict) -> None:
    """Event fleet.delivery_delivered: with P12 = each, the delivery is invoiced at once."""
    eid = payload.get("entity_id")
    if not eid or mode(eid) != "each":
        return
    try:   # system billing: the driver who delivered needs no dispatch right
        bill_deliveries(actor=None, entity_id=eid, ids=[payload.get("id")])
    except Exception:  # noqa: BLE001 — billing never breaks the delivery; listed in fleet/billing to redo by hand
        logger.warning("delivery %s not billed", payload.get("id"), exc_info=True)
