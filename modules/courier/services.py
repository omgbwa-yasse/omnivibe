"""Rules of module 93 v0.2 (RG01–RG18). Cash on delivery goes through module 28 (payments).
docs/02-fonctionnalites.md."""

from __future__ import annotations

import datetime as dt
import math
import secrets
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Avg, Count, Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import emit, payload, require

from .models import (
    CashRemittance,
    Courier,
    CourierDocument,
    CourierOrder,
    CourierPayout,
    Incident,
    Merchant,
    MerchantPayout,
    OrderEvent,
    Rating,
    Route,
    ServiceLevel,
    Stop,
    TrackPoint,
    Zone,
    ZoneFare,
)

M = "courier"
CENT = Decimal("0.01")
ZERO = Decimal("0")
ONE = Decimal("1")
# RG02 load a vehicle carries (kg)
VEHICLE_MAX_KG = {"foot": 5, "bike": 10, "moto": 30, "car": 200, "van": 800}


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def _d(key, entity_id) -> Decimal:
    return Decimal(str(_p(key, entity_id)))


def haversine(lat1, lng1, lat2, lng2) -> float:
    """Great-circle distance in km."""
    p1, p2 = math.radians(float(lat1)), math.radians(float(lat2))
    dp, dl = p2 - p1, math.radians(float(lng2) - float(lng1))
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def _event(o: CourierOrder, code: str, note: str = "", lat=None, lng=None) -> None:
    OrderEvent.objects.create(
        entity_id=o.entity_id, order=o, code=code, at=timezone.now(), lat=lat, lng=lng, note=note[:255]
    )


# ── RG01 pricing ──────────────────────────────────────────────────────────────────────────────


def zone_of(entity_id: int, lat, lng) -> Zone | None:
    """The nearest active zone whose circle contains the point."""
    if lat is None or lng is None:
        return None
    best = None
    for z in Zone.objects.filter(entity_id=entity_id, is_active=True, lat__isnull=False):
        d = haversine(lat, lng, z.lat, z.lng)
        if d <= float(z.radius_km) and (best is None or d < best[0]):
            best = (d, z)
    return best[1] if best else None


def zone_fare(entity_id: int, a: Zone | None, b: Zone | None) -> Decimal | None:
    if not (a and b):
        return None
    f = (
        ZoneFare.objects.filter(entity_id=entity_id)
        .filter(Q(from_zone=a, to_zone=b) | Q(from_zone=b, to_zone=a))
        .first()
    )
    return f.price if f else None


def quote(
    entity_id: int,
    km: Decimal,
    *,
    fare: Decimal | None = None,
    level: ServiceLevel | None = None,
    weight: Decimal = ZERO,
) -> Decimal:
    """RG01 price = zone fare, or base + km × rate; × service multiplier; + weight above P11 × P12; ≥ minimum."""
    price = fare if fare is not None else _d("price.base", entity_id) + km * _d("price.per_km", entity_id)
    if level is not None:
        price *= level.multiplier
    extra_kg = max(ZERO, Decimal(weight or 0) - _d("weight.included_kg", entity_id))
    price += extra_kg * _d("weight.per_kg", entity_id)
    return max(price, _d("price.minimum", entity_id)).quantize(ONE, ROUND_HALF_UP)


def path_km(o: CourierOrder) -> Decimal:
    """RG08 distance through pickup, the stops in sequence and the drop-off, × road factor (P04)."""
    pts = [(o.pickup_lat, o.pickup_lng)]
    if o.pk:
        pts += [(s.lat, s.lng) for s in o.stops.all()]
    pts.append((o.dropoff_lat, o.dropoff_lng))
    pts = [p for p in pts if None not in p]
    km = sum(haversine(*pts[i], *pts[i + 1]) for i in range(len(pts) - 1)) if len(pts) > 1 else 0
    return (Decimal(str(km)) * _d("price.road_factor", o.entity_id)).quantize(CENT)


def price_order(o: CourierOrder) -> None:
    o.pickup_zone = zone_of(o.entity_id, o.pickup_lat, o.pickup_lng)
    o.dropoff_zone = zone_of(o.entity_id, o.dropoff_lat, o.dropoff_lng)
    o.distance_km = path_km(o)
    fare = zone_fare(o.entity_id, o.pickup_zone, o.dropoff_zone) if not (o.pk and o.stops.exists()) else None
    o.price = quote(o.entity_id, o.distance_km, fare=fare, level=o.service_level, weight=o.weight_kg)


def validate_order(o: CourierOrder) -> None:
    require(o.weight_kg >= 0 and o.cod_amount >= 0, "RG01", _("Weight and amounts must not be negative."))
    require(not o.merchant_id or o.merchant.is_active, "RG12", _("This merchant account is closed."), "merchant")
    if o.pk and o.status != "created":
        return
    price_order(o)
    if not o.delivery_code:
        o.delivery_code = f"{secrets.randbelow(10**4):04d}"


def validate_stop(st: Stop) -> None:
    require(st.order.status == "created", "RG08", _("Stops are set before the assignment."))
    require(st.cod_amount >= 0, "RG08", _("Amounts must not be negative."), "cod_amount")


def reprice(st_or_order) -> None:
    o = st_or_order.order if isinstance(st_or_order, Stop) else st_or_order
    if o.status == "created":
        price_order(o)
        CourierOrder.objects.filter(pk=o.pk).update(
            distance_km=o.distance_km, price=o.price, pickup_zone=o.pickup_zone, dropoff_zone=o.dropoff_zone
        )


# ── RG02, RG03, RG09, RG14 assignment ────────────────────────────────────────────────────────


def busy(c: Courier) -> int:
    return c.orders.filter(status__in=["assigned", "picked_up"]).count()


def cash_held(c: Courier) -> Decimal:
    """RG09 cash collected and not yet remitted by the courier."""
    return c.orders.filter(status="delivered", cod_remitted=False).aggregate(t=Sum("cod_amount"))["t"] or ZERO


def can_take(c: Courier, o: CourierOrder, limit: int) -> str | None:
    if c.status != "available":
        return _("The courier is off duty.")
    if busy(c) >= limit:
        return _("This courier cannot take another order.")
    if o.weight_kg and o.weight_kg > VEHICLE_MAX_KG.get(c.vehicle, 0):
        return _("Too heavy for this vehicle.")
    cap = c.cash_limit or _d("cash.limit", c.entity_id)
    if o.cod_amount and cap and cash_held(c) + o.cod_amount > cap:
        return _("The courier holds too much cash: remit first.")
    return None


def guard_assign(o: CourierOrder, actor, data) -> None:
    """RG02 chosen courier, or the nearest available one within P05 km that can carry the parcel; RG03 at most P06
    orders at once; RG09 cash limit."""
    limit = int(_p("courier.max_parallel", o.entity_id))
    if data.get("courier_id"):
        c = Courier.objects.get(pk=data["courier_id"], entity_id=o.entity_id)
        why = can_take(c, o, limit)
        require(
            why is None, "RG03" if "another" in (why or "") else "RG09" if "cash" in (why or "") else "RG02", why or ""
        )
    else:
        radius = float(_p("assignment.radius_km", o.entity_id))
        best = None
        for c in Courier.objects.filter(entity_id=o.entity_id, status="available", lat__isnull=False):
            if o.pickup_lat is None or can_take(c, o, limit):
                continue
            d = haversine(c.lat, c.lng, o.pickup_lat, o.pickup_lng)
            if d <= radius and (best is None or d < best[0]):
                best = (d, c)
        require(best is not None, "RG02", _("No courier available near the pickup point."))
        c = best[1]
    o.courier, o.assigned_at = c, timezone.now()
    _event(o, "assigned", c.name)


def documents_expired(c: Courier, on=None) -> list[str]:
    on = on or timezone.localdate()
    return [d.get_kind_display() for d in c.documents.filter(expires_on__lt=on)]


def guard_start_shift(c: Courier, actor, data) -> None:
    """RG14 no shift with an expired document; a motorbike or car courier needs a driving licence."""
    bad = documents_expired(c)
    require(not bad, "RG14", _("Expired document: %(d)s.") % {"d": ", ".join(bad)})
    if c.vehicle in ("moto", "car", "van") and _p("documents.licence_required", c.entity_id):
        require(c.documents.filter(kind="licence").exists(), "RG14", _("The driving licence is missing."))


def guard_end_shift(c: Courier, actor, data) -> None:
    require(busy(c) == 0, "RG03", _("The courier still has orders in progress."))


# ── RG04, RG05, RG06, RG08, RG13 pickup, delivery, failure ───────────────────────────────────


def guard_pickup(o: CourierOrder, actor, data) -> None:
    o.picked_at = timezone.now()
    _event(o, "picked_up")


def complete_stop(st: Stop, actor, data) -> Stop:
    """F08 a stop done (or skipped with a reason)."""
    ensure_perm(actor, f"{M}.deliver_order", entity_id=st.entity_id)
    require(st.order.status == "picked_up", "RG08", _("The order is not on its way."))
    st.state = "skipped" if data.get("skipped") else "done"
    st.done_at = timezone.now()
    st.save(update_fields=["state", "done_at"])
    _event(st.order, f"stop_{st.state}", st.address)
    return st


def guard_deliver(o: CourierOrder, actor, data) -> None:
    """RG04 the recipient's code proves the delivery (P07), with the name of the person who received it;
    RG08 every stop done; RG05 cash on delivery recorded in module 28; RG13 lateness against the promise."""
    if _p("delivery.code_required", o.entity_id):
        require(str(data.get("code", "")) == o.delivery_code, "RG04", _("Wrong delivery code."), "code")
    require(not o.stops.filter(state="pending").exists(), "RG08", _("Some stops are not done."))
    o.delivered_to = data.get("delivered_to") or o.recipient_name
    o.proof_photo = data.get("proof_photo") or ""
    o.delivered_at = timezone.now()
    if o.service_level_id:
        o.late = (o.delivered_at - (o.scheduled_for or o.created_at)) > dt.timedelta(
            minutes=o.service_level.max_minutes
        )
    cod = o.cod_amount + (o.stops.filter(state="done").aggregate(t=Sum("cod_amount"))["t"] or ZERO)
    if cod:
        from modules.payments.services import confirm_payment, request_payment

        p = request_payment(
            entity_id=o.entity_id,
            amount=cod,
            method_code=_p("cod.method", o.entity_id),
            actor=actor,
            source=M,
            source_ref=str(o.pk),
            party_id=o.customer_id,
            label=_("Cash on delivery %(n)s") % {"n": o.number},
        )
        confirm_payment(payment=p, actor=actor, reference=data.get("reference", ""))
        o.payment_number = p.number
        o.cod_amount = cod
    _event(o, "delivered", o.delivered_to)


def guard_fail(o: CourierOrder, actor, data) -> None:
    """RG06 a failed delivery is charged P08 % of the price (return trip) and the goods go back."""
    o.price = (o.price * _d("failed.fee_rate", o.entity_id) / 100).quantize(ONE)
    _event(o, "failed", data.get("reason") or "")


def guard_cancel(o: CourierOrder, actor, data) -> None:
    _event(o, "cancelled", data.get("reason") or "")


def validate_incident(i: Incident) -> None:
    require(
        i.order.status in ("assigned", "picked_up", "delivered", "failed"),
        "RG06",
        _("The order is not on its way."),
        "order",
    )


def guard_resolve_incident(i: Incident, actor, data) -> None:
    i.resolution = data.get("resolution") or ""
    require(bool(i.resolution), "RG06", _("Describe the resolution."), "resolution")


def on_incident(sender, instance: Incident, created, **kw) -> None:
    if created:
        _event(instance.order, "incident", instance.type.name)


@transaction.atomic
def ping(c: Courier, actor, data) -> Courier:
    """F05 position sent by the courier's phone (every few seconds while on duty)."""
    require(actor.pk == c.user_id or actor.is_superuser, "RG07", _("Only the courier sends their position."))
    c.lat, c.lng, c.seen_at = Decimal(str(data["lat"])), Decimal(str(data["lng"])), timezone.now()
    c.save(update_fields=["lat", "lng", "seen_at"])
    current = c.orders.filter(status__in=["assigned", "picked_up"]).first()
    TrackPoint.objects.create(entity_id=c.entity_id, courier=c, order=current, lat=c.lat, lng=c.lng, at=c.seen_at)
    return c


def live(o: CourierOrder, actor=None, data=None) -> dict:
    """F06 live tracking for the customer: status, courier position, distance left, history."""
    c = o.courier
    out = {
        "number": o.number,
        "status": o.status,
        "events": [{"at": e.at.isoformat(), "event": e.code} for e in o.events.all()],
    }
    if c and c.lat is not None and o.status in ("assigned", "picked_up"):
        target = (o.pickup_lat, o.pickup_lng) if o.status == "assigned" else (o.dropoff_lat, o.dropoff_lng)
        out.update(
            courier=c.name,
            lat=str(c.lat),
            lng=str(c.lng),
            seen_at=c.seen_at.isoformat(),
            km_left=round(haversine(c.lat, c.lng, *target), 2) if None not in target else None,
        )
    return out


def validate_rating(r: Rating) -> None:
    """RG16 1 to 5, only on a delivered order."""
    require(1 <= r.score <= 5, "RG16", _("The score is between 1 and 5."), "score")
    require(r.order.status == "delivered", "RG16", _("Only a delivered order is rated."), "order")


# ── RG15 routes ───────────────────────────────────────────────────────────────────────────────


def sequence_route(r: Route) -> Decimal:
    """RG15 nearest-neighbour order of the drop-offs from the courier's position (or the first pickup)."""
    orders = list(r.orders.exclude(status__in=CourierOrder.FINAL))
    if not orders:
        return ZERO
    c = r.courier
    here = (c.lat, c.lng) if c.lat is not None else (orders[0].pickup_lat, orders[0].pickup_lng)
    total, seq = 0.0, 1
    while orders:
        nxt = min(
            orders,
            key=lambda o: (
                haversine(*here, o.dropoff_lat, o.dropoff_lng)
                if None not in (*here, o.dropoff_lat, o.dropoff_lng)
                else 1e9
            ),
        )
        if None not in (*here, nxt.dropoff_lat, nxt.dropoff_lng):
            total += haversine(*here, nxt.dropoff_lat, nxt.dropoff_lng)
            here = (nxt.dropoff_lat, nxt.dropoff_lng)
        CourierOrder.objects.filter(pk=nxt.pk).update(sequence=seq)
        seq += 1
        orders.remove(nxt)
    return (Decimal(str(total)) * _d("price.road_factor", r.entity_id)).quantize(CENT)


def guard_start_route(r: Route, actor, data) -> None:
    """RG15 the route assigns its orders to its courier, in sequence (no parallel limit: planned round)."""
    require(r.courier.status == "available", "RG15", _("The courier is off duty."))
    orders = list(r.orders.filter(status="created"))
    require(bool(orders), "RG15", _("The route has no order to deliver."))
    r.distance_km = sequence_route(r)
    now = timezone.now()
    for o in orders:
        CourierOrder.objects.filter(pk=o.pk).update(courier=r.courier, assigned_at=now, status="assigned")
        _event(o, "assigned", r.number)


def guard_close_route(r: Route, actor, data) -> None:
    require(
        not r.orders.exclude(status__in=CourierOrder.FINAL).exists(),
        "RG15",
        _("Some orders of the route are not finished."),
    )


def plan_action(r: Route, actor, data) -> dict:
    ensure_perm(actor, f"{M}.dispatch_order", entity_id=r.entity_id)
    km = sequence_route(r)
    Route.objects.filter(pk=r.pk).update(distance_km=km)
    return {"distance_km": str(km), "orders": [o.number for o in r.orders.order_by("sequence")]}


# ── RG10 cash remittance ──────────────────────────────────────────────────────────────────────


def cash_to_remit(*, entity_id: int, courier_id=None) -> list[dict]:
    """R01 cash collected on delivery and not yet handed over, by courier."""
    qs = CourierOrder.objects.filter(entity_id=entity_id, status="delivered", cod_amount__gt=0, cod_remitted=False)
    if courier_id:
        qs = qs.filter(courier_id=courier_id)
    out: dict = {}
    for o in qs.select_related("courier"):
        r = out.setdefault(o.courier_id, {"courier": o.courier.name, "orders": 0, "amount": ZERO})
        r["orders"] += 1
        r["amount"] += o.cod_amount
    return list(out.values())


@transaction.atomic
def remit(c: Courier, actor, data) -> dict:
    """F07 / RG10 the courier hands over the cash collected: a remittance compares expected and received; within
    P14 it is validated and the orders are settled, otherwise it waits as disputed."""
    ensure_perm(actor, f"{M}.settle_courier", entity_id=c.entity_id)
    qs = CourierOrder.objects.filter(
        courier=c, status="delivered", cod_amount__gt=0, cod_remitted=False, remittance__isnull=True
    )
    expected = qs.aggregate(t=Sum("cod_amount"))["t"] or ZERO
    got = data.get("received")
    received = expected if got in (None, "") else Decimal(str(got))
    diff = received - expected
    ok = abs(diff) <= _d("remit.tolerance", c.entity_id)
    rem = CashRemittance.objects.create(
        entity_id=c.entity_id,
        courier=c,
        date=timezone.localdate(),
        expected=expected,
        received=received,
        difference=diff,
        status="validated" if ok else "disputed",
        created_by=actor,
    )
    n = qs.update(remittance=rem, cod_remitted=ok)
    if ok:
        emit("courier.cash.remitted", payload(c, actor, orders=n))
    return {"orders": n} if ok else {"orders": n, "disputed": str(diff)}


def guard_validate_remittance(r: CashRemittance, actor, data) -> None:
    """A disputed remittance is validated with the manager's reason (shortfall recovered or written off)."""
    require(bool(data.get("reason")), "RG10", _("Give the reason."), "reason")
    r.orders.update(cod_remitted=True)


# ── RG11, RG12 payouts ────────────────────────────────────────────────────────────────────────


def _period(obj) -> tuple[dt.datetime, dt.datetime]:
    tz = timezone.get_current_timezone()
    return (dt.datetime.combine(obj.start, dt.time.min, tz), dt.datetime.combine(obj.end, dt.time.max, tz))


def validate_courier_payout(p: CourierPayout) -> None:
    """RG11 per delivery (P15) + commission % of the price, for deliveries of the period not yet paid."""
    require(p.start <= p.end, "RG11", _("Invalid period."), "end")
    a, b = _period(p)
    qs = CourierOrder.objects.filter(
        courier=p.courier, status="delivered", delivered_at__range=(a, b), courier_payout__isnull=True
    )
    p.deliveries = qs.count()
    price = qs.aggregate(t=Sum("price"))["t"] or ZERO
    p.amount = (p.deliveries * _d("pay.per_delivery", p.entity_id) + price * p.courier.commission_rate / 100).quantize(
        ONE, ROUND_HALF_UP
    )


def link_courier_payout(sender, instance: CourierPayout, created, **kw) -> None:
    if created:
        a, b = _period(instance)
        CourierOrder.objects.filter(
            courier=instance.courier, status="delivered", delivered_at__range=(a, b), courier_payout__isnull=True
        ).update(courier_payout=instance)


def validate_merchant_payout(p: MerchantPayout) -> None:
    """RG12 cash collected (remitted by couriers) − delivery prices when billed from the cash − COD fee %."""
    require(p.start <= p.end, "RG12", _("Invalid period."), "end")
    a, b = _period(p)
    qs = CourierOrder.objects.filter(
        merchant=p.merchant,
        status__in=("delivered", "failed"),
        delivered_at__range=(a, b),
        merchant_payout__isnull=True,
    )
    require(
        not qs.filter(status="delivered", cod_amount__gt=0, cod_remitted=False).exists(),
        "RG12",
        _("Some cash of this period is not remitted by the couriers yet."),
    )
    p.order_count = qs.count()
    p.cod_collected = qs.aggregate(t=Sum("cod_amount"))["t"] or ZERO
    p.delivery_fees = (qs.aggregate(t=Sum("price"))["t"] or ZERO) if p.merchant.billing == "from_cod" else ZERO
    rate = p.merchant.cod_fee_rate or _d("merchant.cod_fee_rate", p.entity_id)
    p.cod_fees = (p.cod_collected * rate / 100).quantize(ONE, ROUND_HALF_UP)
    p.net = p.cod_collected - p.delivery_fees - p.cod_fees


def link_merchant_payout(sender, instance: MerchantPayout, created, **kw) -> None:
    if created:
        a, b = _period(instance)
        CourierOrder.objects.filter(
            merchant=instance.merchant,
            status__in=("delivered", "failed"),
            delivered_at__range=(a, b),
            merchant_payout__isnull=True,
        ).update(merchant_payout=instance)


def guard_pay(p, actor, data) -> None:
    p.reference = data.get("reference") or ""
    require(bool(p.reference), "RG11", _("Enter the payment reference."), "reference")


# ── Reports and daily task ────────────────────────────────────────────────────────────────────


def performance(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R02 deliveries, success rate, on-time rate, average rating over a period."""
    tz = timezone.get_current_timezone()
    qs = CourierOrder.objects.filter(
        entity_id=entity_id,
        created_at__range=(dt.datetime.combine(start, dt.time.min, tz), dt.datetime.combine(end, dt.time.max, tz)),
    )
    agg = qs.aggregate(
        n=Count("id"),
        ok=Count("id", filter=Q(status="delivered")),
        fail=Count("id", filter=Q(status="failed")),
        late=Count("id", filter=Q(late=True)),
    )
    rating = Rating.objects.filter(order__in=qs).aggregate(a=Avg("score"))["a"]
    done = agg["ok"] + agg["fail"]
    return {
        "orders": agg["n"],
        "delivered": agg["ok"],
        "failed": agg["fail"],
        "success_rate": round(100 * agg["ok"] / done, 1) if done else None,
        "on_time_rate": round(100 * (agg["ok"] - agg["late"]) / agg["ok"], 1) if agg["ok"] else None,
        "rating": round(rating, 2) if rating else None,
    }


def anonymize(entity_id=None, on=None) -> int:
    """RG18 recipient name and phone erased P17 days after a finished order (personal data, module 125)."""
    on = on or timezone.now()
    n = 0
    qs = CourierOrder.objects.filter(status__in=CourierOrder.FINAL).exclude(recipient_phone="")
    if entity_id:
        qs = qs.filter(entity_id=entity_id)
    for o in qs.only("pk", "entity_id", "updated_at"):
        if (on - o.updated_at).days >= int(_p("privacy.anonymize_days", o.entity_id)):
            n += CourierOrder.objects.filter(pk=o.pk).update(recipient_name="—", recipient_phone="")
            Stop.objects.filter(order_id=o.pk).update(contact_name="", contact_phone="")
    return n


def daily(on=None) -> dict:
    """Scheduled task: anonymize old recipients, alert on documents expiring within 30 days, cash over limit."""
    today = timezone.localdate()
    docs = CourierDocument.objects.filter(expires_on__range=(today, today + dt.timedelta(days=30))).count()
    over = 0
    for c in Courier.objects.filter(status="available"):
        cap = c.cash_limit or _d("cash.limit", c.entity_id)
        if cap and cash_held(c) > cap:
            over += 1
            emit("courier.cash.over_limit", payload(c, None, held=str(cash_held(c))))
    return {"anonymized": anonymize(on=on), "documents_expiring": docs, "cash_over_limit": over}


def merchants_active(entity_id: int) -> int:
    return Merchant.objects.filter(entity_id=entity_id, is_active=True).count()


def open_incidents(entity_id: int) -> int:
    return Incident.objects.filter(entity_id=entity_id, status="open").count()
