"""Rules of module 92 v0.2 (RG01–RG16). docs/02-fonctionnalites.md."""

from __future__ import annotations

import datetime as dt
import math
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Count, F, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import bill, emit, payload, require

from .models import (
    BillingStatement,
    CountLine,
    CycleCount,
    Discrepancy,
    Item,
    Location,
    Movement,
    Order,
    OrderLine,
    Parcel,
    PickTask,
    PutawayTask,
    Receipt,
    StockUnit,
    StorageAgreement,
    TariffLine,
    ValueAddedService,
    Wave,
)

M = "warehousing"
ZERO = Decimal("0")
CENT = Decimal("0.01")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def _today():
    return timezone.localdate()


# ── RG08 GS1 keys ─────────────────────────────────────────────────────────────────────────────


def gs1_check_digit(body: str) -> int:
    """GS1 modulo 10: weights 3 and 1 from the right of the body."""
    total = sum(int(c) * (3 if i % 2 == 0 else 1) for i, c in enumerate(reversed(body)))
    return (10 - total % 10) % 10


def gtin_valid(code: str) -> bool:
    """RG08 GTIN-8, -12, -13 or -14 with a valid check digit."""
    code = (code or "").strip()
    return code.isdigit() and len(code) in (8, 12, 13, 14) and gs1_check_digit(code[:-1]) == int(code[-1])


def sscc_for(prefix: str, serial: int, extension: int = 0) -> str:
    """RG08 SSCC = extension digit + GS1 company prefix + serial reference, 17 digits + check digit."""
    body = f"{extension}{prefix}"
    body += str(serial).zfill(17 - len(body))
    return body + str(gs1_check_digit(body))


def sscc_valid(code: str) -> bool:
    return bool(code) and code.isdigit() and len(code) == 18 and gs1_check_digit(code[:-1]) == int(code[-1])


def validate_item(i: Item) -> None:
    require(not i.barcode or gtin_valid(i.barcode), "RG08", _("Invalid GTIN (check digit)."), "barcode")
    require(
        i.units_per_pallet >= 1 and i.units_per_carton >= 1,
        "RG01",
        _("Units per pallet must be ≥ 1."),
        "units_per_pallet",
    )


def label_parcel(sender, instance: Parcel, created, **kw) -> None:
    """RG15 SSCC of a new parcel from the GS1 company prefix (P07)."""
    prefix = str(_p("gs1.company_prefix", instance.entity_id) or "")
    if created and not instance.sscc and prefix.isdigit():
        Parcel.objects.filter(pk=instance.pk).update(sscc=sscc_for(prefix, instance.pk))


# ── RG01 put-away rules ───────────────────────────────────────────────────────────────────────


def pallets_at(location: Location) -> int:
    total = 0
    for u in location.units.filter(quantity__gt=0).select_related("item"):
        total += math.ceil(u.quantity / u.item.units_per_pallet)
    return total


def weight_at(location: Location) -> Decimal:
    return sum(
        (u.quantity * u.item.unit_weight_kg for u in location.units.filter(quantity__gt=0).select_related("item")), ZERO
    )


def can_store(loc: Location, item: Item, qty: Decimal, held: bool = False) -> str | None:
    """RG01 why `qty` of `item` cannot go to `loc` (None when it can)."""
    if loc.blocked:
        return _("Location %(l)s is blocked.") % {"l": loc.code}
    if loc.zone_id:
        if loc.zone.kind == "quarantine" and not held:
            return _("Location %(l)s is a quarantine zone.") % {"l": loc.code}
    if item.storage_condition != "ambient" and not (
        loc.zone_id and loc.zone.kind in (item.storage_condition, "quarantine")
    ):
        return _("%(s)s needs a %(k)s zone.") % {"s": item.sku, "k": item.get_storage_condition_display()}
    if pallets_at(loc) + math.ceil(qty / item.units_per_pallet) > loc.capacity_pallets:
        return _("Location %(l)s is full.") % {"l": loc.code}
    if loc.max_weight_kg and weight_at(loc) + qty * item.unit_weight_kg > loc.max_weight_kg:
        return _("Location %(l)s would exceed its maximum weight.") % {"l": loc.code}
    return None


def validate_location(loc: Location) -> None:
    if loc.type_id and loc.pk is None:
        loc.capacity_pallets = loc.capacity_pallets if loc.capacity_pallets != 1 else loc.type.capacity_pallets
        loc.max_weight_kg = loc.max_weight_kg or loc.type.max_weight_kg
    require(
        not loc.zone_id or loc.zone.warehouse_id == loc.warehouse_id,
        "RG01",
        _("The zone belongs to another warehouse."),
        "zone",
    )


def suggest_location(item: Item, qty: Decimal, warehouse_id=None, entity_id=None) -> Location | None:
    """RG10 guided put-away: a location already holding the item with room, else the emptiest compatible one."""
    qs = Location.objects.filter(entity_id=entity_id or item.entity_id, blocked=False).exclude(kind="dock")
    if warehouse_id:
        qs = qs.filter(warehouse_id=warehouse_id)
    same = qs.filter(units__item=item, units__quantity__gt=0).distinct()
    for loc in list(same) + sorted(qs.exclude(pk__in=same), key=lambda x: (pallets_at(x), x.code)):
        if can_store(loc, item, qty) is None:
            return loc
    return None


# ── Inbound: RG01, RG02, RG09, RG10 ──────────────────────────────────────────────────────────


def guard_arrive(r: Receipt, actor, data) -> None:
    r.arrived_at = timezone.now()
    r.truck_plate = data.get("truck_plate") or r.truck_plate
    r.seal = data.get("seal") or r.seal


def _agreement_active(r: Receipt) -> None:
    require(
        StorageAgreement.objects.filter(entity_id=r.entity_id, customer_id=r.customer_id, status="active").exists(),
        "RG01",
        _("No active storage agreement."),
    )


def _discrepancy(r: Receipt, line, kind: str, qty: Decimal, note: str = "") -> None:
    Discrepancy.objects.create(
        entity_id=r.entity_id,
        receipt=r,
        line=line,
        kind=kind,
        quantity=qty,
        note=note,
    )


def guard_receive(r: Receipt, actor, data) -> None:
    """RG01 client under active agreement; a line goes to its chosen location (checked) or to the dock with a
    guided put-away task (RG10). RG02 expiry and minimum shelf life. RG09 differences and damages recorded,
    damaged or short-life goods in quarantine."""
    _agreement_active(r)
    require(r.lines.exists(), "RG01", _("The receipt has no line."))
    on = _today()
    tol = Decimal(str(_p("receipt.tolerance_pct", r.entity_id)))
    for line in r.lines.select_related("item", "location"):
        item = line.item
        require(item.customer_id == r.customer_id, "RG05", _("The item belongs to another client."))
        qty = line.received_quantity or line.expected_quantity
        good = qty - line.damaged_quantity
        require(good >= 0, "RG09", _("More damaged than received."))
        if item.tracks_expiry:
            require(line.expiry_date is not None, "RG02", _("The expiry date is required for this item."))
        min_life = max(item.min_shelf_life_days, int(_p("receipt.min_shelf_life_days", r.entity_id)))
        short_life = bool(item.tracks_expiry and min_life and (line.expiry_date - on).days < min_life)
        loc = line.location
        if loc is None:
            require(r.dock_id is not None, "RG01", _("Choose an unblocked location for each line."))
        else:
            why = can_store(loc, item, qty, held=short_life)
            require(why is None, "RG01", why or "")
        line.received_quantity = qty
        line.save(update_fields=["received_quantity"])
        diff = qty - line.expected_quantity
        if diff and abs(diff) * 100 > tol * line.expected_quantity:
            _discrepancy(r, line, "over" if diff > 0 else "short", abs(diff))
        target = loc or r.dock
        if good:
            u = StockUnit.objects.create(
                entity_id=r.entity_id,
                customer_id=r.customer_id,
                item=item,
                location=target,
                lot=line.lot,
                expiry_date=line.expiry_date,
                sscc=line.sscc,
                received_on=on,
                quantity=good,
                hold="quarantine" if short_life else "available",
                hold_reason=_("Short shelf life") if short_life else "",
            )
            if short_life:
                _discrepancy(r, line, "shelf_life", good, str(line.expiry_date))
            if loc is None:
                sug = suggest_location(item, good, target.warehouse_id, r.entity_id)
                PutawayTask.objects.create(entity_id=r.entity_id, unit=u, receipt=r, suggested=sug, created_by=actor)
        if line.damaged_quantity:
            StockUnit.objects.create(
                entity_id=r.entity_id,
                customer_id=r.customer_id,
                item=item,
                location=target,
                lot=line.lot,
                expiry_date=line.expiry_date,
                received_on=on,
                quantity=line.damaged_quantity,
                hold="quarantine",
                hold_reason=_("Damaged"),
            )
            _discrepancy(r, line, "damaged", line.damaged_quantity)
        Movement.objects.create(
            entity_id=r.entity_id,
            kind="in",
            customer_id=r.customer_id,
            item=item,
            quantity=qty,
            date=on,
            to_location=target,
            lot=line.lot,
            reference=r.number,
        )
    r.received_on = on


def guard_putaway(t: PutawayTask, actor, data) -> None:
    """RG10 put away to the suggested location or another valid one."""
    loc_id = data.get("location_id") or t.suggested_id
    require(bool(loc_id), "RG10", _("Choose the location."), "location_id")
    loc = Location.objects.get(pk=loc_id, entity_id=t.entity_id)
    why = can_store(loc, t.unit.item, t.unit.quantity, held=t.unit.hold != "available")
    require(why is None, "RG01", why or "")
    u = t.unit
    Movement.objects.create(
        entity_id=u.entity_id,
        kind="move",
        customer_id=u.customer_id,
        item=u.item,
        quantity=u.quantity,
        date=_today(),
        from_location=u.location,
        to_location=loc,
        lot=u.lot,
        reference=t.receipt.number if t.receipt_id else "",
    )
    u.location = loc
    u.save(update_fields=["location"])
    t.location, t.done_at = loc, timezone.now()


def guard_notify_discrepancy(d: Discrepancy, actor, data) -> None:
    require(bool(d.quantity), "RG09", _("The quantity is required."))


# ── Stock: availability, holds, relocation ───────────────────────────────────────────────────


def available(item: Item) -> Decimal:
    agg = item.units.filter(hold="available").aggregate(q=Sum("quantity"), r=Sum("reserved"))
    return (agg["q"] or ZERO) - (agg["r"] or ZERO)


def hold_unit(unit: StockUnit, actor, data) -> StockUnit:
    """RG14 put a unit on hold (quarantine or blocked by the client): no allocation while held."""
    ensure_perm(actor, f"{M}.move_stockunit", entity_id=unit.entity_id)
    kind = data.get("hold") or "quarantine"
    require(kind in ("quarantine", "blocked"), "RG14", _("Unknown hold."), "hold")
    require(unit.reserved == 0, "RG14", _("Part of this stock is allocated to an order."))
    unit.hold, unit.hold_reason = kind, data.get("reason") or ""
    unit.save(update_fields=["hold", "hold_reason"])
    return unit


def release_unit(unit: StockUnit, actor, data) -> StockUnit:
    ensure_perm(actor, f"{M}.move_stockunit", entity_id=unit.entity_id)
    if unit.expiry_date:
        require(unit.expiry_date >= _today(), "RG14", _("Expired stock cannot be released."))
    unit.hold, unit.hold_reason = "available", data.get("reason") or ""
    unit.save(update_fields=["hold", "hold_reason"])
    return unit


@transaction.atomic
def relocate(unit: StockUnit, actor, data) -> StockUnit:
    """F05 move a stock unit to another location (same rules as put-away)."""
    ensure_perm(actor, f"{M}.move_stockunit", entity_id=unit.entity_id)
    to = Location.objects.get(pk=data["location_id"], entity_id=unit.entity_id)
    require(unit.reserved == 0, "RG01", _("Part of this stock is allocated to an order."))
    why = can_store(to, unit.item, unit.quantity, held=unit.hold != "available")
    require(why is None, "RG01", _("The target location is blocked or full.") + (f" {why}" if why else ""))
    Movement.objects.create(
        entity_id=unit.entity_id,
        kind="move",
        customer_id=unit.customer_id,
        item=unit.item,
        quantity=unit.quantity,
        date=_today(),
        from_location=unit.location,
        to_location=to,
        lot=unit.lot,
    )
    unit.location = to
    unit.save(update_fields=["location"])
    return unit


# ── Outbound: RG02, RG03, RG05, RG11, RG15 ───────────────────────────────────────────────────


def validate_order_line(ln: OrderLine) -> None:
    require(ln.order.status == "open", "RG11", _("The order is already allocated."))
    require(ln.item.customer_id == ln.order.customer_id, "RG05", _("The item belongs to another client."), "item")
    require(ln.quantity > 0, "RG03", _("The quantity must be positive."), "quantity")


def allocate(o: Order) -> None:
    """RG02 FEFO for items with expiry, otherwise FIFO; minimum shelf life of the order; requested lot.
    RG03 never more than the available stock; RG05 only the order's client stock. Reserves the units."""
    if o.tasks.filter(status="open").exists():
        return
    on = _today()
    for line in o.lines.select_related("item"):
        item = line.item
        require(item.customer_id == o.customer_id, "RG05", _("The item belongs to another client."))
        units = StockUnit.objects.select_for_update().filter(item=item, hold="available", quantity__gt=F("reserved"))
        if line.lot:
            units = units.filter(lot=line.lot)
        if item.tracks_expiry:
            units = units.filter(expiry_date__gte=on + dt.timedelta(days=o.min_shelf_life_days))
        order = ("expiry_date", "received_on", "id") if item.tracks_expiry else ("received_on", "id")
        units = list(units.order_by(*order))
        free = sum((u.quantity - u.reserved for u in units), ZERO)
        require(free >= line.quantity, "RG03", _("Not enough stock of %(s)s.") % {"s": item.sku})
        remaining = line.quantity
        for u in units:
            take = min(u.quantity - u.reserved, remaining)
            if take <= 0:
                continue
            PickTask.objects.create(
                entity_id=o.entity_id, order=o, line=line, unit=u, location=u.location, quantity=take
            )
            StockUnit.objects.filter(pk=u.pk).update(reserved=F("reserved") + take)
            remaining -= take
            if not remaining:
                break


def guard_allocate(o: Order, actor, data) -> None:
    require(o.lines.exists(), "RG11", _("The order has no line."))
    allocate(o)


def confirm_task(t: PickTask, picked: Decimal, actor) -> None:
    """RG03 pick a task: stock and reservation decrease; a short pick frees the rest of the reservation."""
    require(t.status == "open", "RG11", _("This task is already picked."))
    require(0 <= picked <= t.quantity, "RG11", _("More than the task quantity."), "picked_quantity")
    u = StockUnit.objects.select_for_update().get(pk=t.unit_id)
    u.quantity -= picked
    u.reserved -= t.quantity
    u.save(update_fields=["quantity", "reserved"])
    if picked:
        Movement.objects.create(
            entity_id=t.entity_id,
            kind="out",
            customer_id=u.customer_id,
            item_id=u.item_id,
            quantity=picked,
            date=_today(),
            from_location=t.location,
            lot=u.lot,
            reference=t.order.number,
        )
    PickTask.objects.filter(pk=t.pk).update(picked_quantity=picked, status="picked")
    OrderLine.objects.filter(pk=t.line_id).update(picked_quantity=F("picked_quantity") + picked)


@transaction.atomic
def pick_task(t: PickTask, actor, data) -> PickTask:
    """F09 confirm one pick task (scanned quantity, short pick allowed)."""
    ensure_perm(actor, f"{M}.pick_order", entity_id=t.entity_id)
    qty = data.get("picked_quantity")
    confirm_task(t, t.quantity if qty in (None, "") else Decimal(str(qty)), actor)
    t.refresh_from_db()
    return t


def guard_pick(o: Order, actor, data) -> None:
    """Picks every open task (allocating first when the order is still open)."""
    if o.status == "open":
        require(o.lines.exists(), "RG11", _("The order has no line."))
        allocate(o)
    for t in o.tasks.filter(status="open"):
        confirm_task(t, t.quantity, actor)


def guard_cancel_order(o: Order, actor, data) -> None:
    """Cancelling an allocated order frees its reservations."""
    for t in o.tasks.filter(status="open"):
        StockUnit.objects.filter(pk=t.unit_id).update(reserved=F("reserved") - t.quantity)
        PickTask.objects.filter(pk=t.pk).update(status="cancelled")


def guard_ship(o: Order, actor, data) -> None:
    """RG15 with P10, an order ships only packed in labelled parcels."""
    if _p("ship.require_parcels", o.entity_id):
        require(o.parcels.exists(), "RG15", _("Pack the order in parcels first."))
    o.tracking_number = data.get("tracking_number") or o.tracking_number


def effect_ship(o: Order, actor, data) -> None:
    o.shipped_on = _today()


def validate_parcel(p: Parcel) -> None:
    require(p.order.status in ("picked",), "RG15", _("Only a picked order is packed."), "order")


# ── Waves (RG11) ──────────────────────────────────────────────────────────────────────────────


def guard_release_wave(w: Wave, actor, data) -> None:
    orders = list(w.orders.filter(status="open"))
    require(bool(orders), "RG11", _("The wave has no open order."))
    for o in sorted(orders, key=lambda x: (x.priority, x.pk)):
        require(o.lines.exists(), "RG11", _("Order %(n)s has no line.") % {"n": o.number})
        allocate(o)
        Order.objects.filter(pk=o.pk).update(status="allocated")


def guard_close_wave(w: Wave, actor, data) -> None:
    require(
        not w.orders.filter(status__in=("open", "allocated")).exists(),
        "RG11",
        _("Some orders of the wave are not picked."),
    )


def pick_list(w: Wave, actor=None, data=None) -> list[dict]:
    """R06 pick list of a wave sorted by location (picking path)."""
    return [
        {
            "location": t.location.code,
            "sku": t.unit.item.sku,
            "lot": t.unit.lot,
            "quantity": str(t.quantity),
            "order": t.order.number,
        }
        for t in PickTask.objects.filter(order__wave=w, status="open").select_related("location", "unit__item", "order")
    ]


# ── Cycle counts (RG12) ───────────────────────────────────────────────────────────────────────


def guard_start_count(c: CycleCount, actor, data) -> None:
    units = StockUnit.objects.filter(entity_id=c.entity_id, quantity__gt=0)
    if c.zone_id:
        units = units.filter(location__zone=c.zone)
    for u in units.select_related("item"):
        CountLine.objects.create(
            entity_id=c.entity_id,
            count=c,
            unit=u,
            location_id=u.location_id,
            item=u.item,
            lot=u.lot,
            expected_quantity=u.quantity,
            created_by=actor,
        )


def validate_count_line(ln: CountLine) -> None:
    require(ln.count.status == "counting", "RG12", _("The count is not in progress."))
    require(
        ln.counted_quantity is None or ln.counted_quantity >= 0, "RG12", _("Negative quantity."), "counted_quantity"
    )


def guard_validate_count(c: CycleCount, actor, data) -> None:
    """RG12 every line counted; a difference above P09 % needs a reason; differences booked as adjustments."""
    lines = list(c.lines.select_related("unit", "item"))
    require(all(ln.counted_quantity is not None for ln in lines), "RG12", _("Some lines are not counted."))
    tol = Decimal(str(_p("count.tolerance_pct", c.entity_id)))
    on = _today()
    for ln in lines:
        diff = ln.counted_quantity - ln.expected_quantity
        if not diff:
            continue
        require(
            abs(diff) * 100 <= tol * max(ln.expected_quantity, Decimal("1")) or ln.reason_id,
            "RG12",
            _("Give the reason of the difference on %(s)s.") % {"s": ln.item.sku},
        )
        u = ln.unit
        if u is None:
            u = StockUnit.objects.create(
                entity_id=c.entity_id,
                customer_id=ln.item.customer_id,
                item=ln.item,
                location_id=ln.location_id,
                lot=ln.lot,
                received_on=on,
                quantity=0,
            )
        require(u.quantity + diff >= u.reserved, "RG12", _("Allocated stock cannot go below its reservation."))
        StockUnit.objects.filter(pk=u.pk).update(quantity=F("quantity") + diff)
        Movement.objects.create(
            entity_id=c.entity_id,
            kind="adjust",
            customer_id=u.customer_id,
            item=ln.item,
            quantity=diff,
            date=on,
            from_location_id=ln.location_id,
            lot=ln.lot,
            reference=c.number,
        )
    Location.objects.filter(pk__in={ln.location_id for ln in lines}).update(last_counted_on=on)


# ── Billing (RG04, RG06, RG07, RG13, RG16) ────────────────────────────────────────────────────


def pallet_days(*, entity_id: int, customer_id, start: dt.date, end: dt.date) -> int:
    """RG04 Σ over each day of the period of the pallets occupied at day end (per item, rounded up)."""
    moves = list(
        Movement.objects.filter(
            entity_id=entity_id, customer_id=customer_id, date__lte=end, kind__in=["in", "out", "adjust"]
        ).select_related("item")
    )
    upp = {m.item_id: m.item.units_per_pallet for m in moves}
    total = 0
    day = start
    while day <= end:
        per_item: dict[int, Decimal] = {}
        for m in moves:
            if m.date <= day:
                sign = -1 if m.kind == "out" else 1
                per_item[m.item_id] = per_item.get(m.item_id, ZERO) + sign * m.quantity
        total += sum(math.ceil(q / upp[i]) for i, q in per_item.items() if q > 0)
        day += dt.timedelta(days=1)
    return total


def validate_service(v: ValueAddedService) -> None:
    require(v.tariff.agreement_id == v.agreement_id, "RG13", _("The tariff belongs to another agreement."), "tariff")
    require(v.tariff.kind == "service", "RG13", _("Choose a value-added service tariff."), "tariff")
    require(v.quantity > 0, "RG13", _("The quantity must be positive."), "quantity")
    require(
        v.agreement.billed_until is None or v.date > v.agreement.billed_until,
        "RG07",
        _("This period is already billed."),
        "date",
    )


def validate_tariff(t: TariffLine) -> None:
    require(t.rate >= 0, "RG06", _("The rate must not be negative."), "rate")
    require(t.kind != "m2_month" or t.quantity > 0, "RG06", _("Enter the dedicated area in m²."), "quantity")


@transaction.atomic
def bill_period(agr: StorageAgreement, actor, data) -> dict:
    """RG06 storage (pallet-days × rate) + handling in/out (units × rates) + tariff lines (orders, picked lines,
    dedicated area, value-added services); RG16 minimum monthly; RG07 no overlap; a statement keeps the detail."""
    ensure_perm(actor, f"{M}.bill_storageagreement", entity_id=agr.entity_id)
    start, end = dt.date.fromisoformat(data["start"]), dt.date.fromisoformat(data["end"])
    require(agr.status == "active" and start <= end, "RG06", _("Invalid period or agreement."))
    require(agr.billed_until is None or start > agr.billed_until, "RG07", _("This period is already billed."))
    pdays = pallet_days(entity_id=agr.entity_id, customer_id=agr.customer_id, start=start, end=end)
    qs = Movement.objects.filter(entity_id=agr.entity_id, customer_id=agr.customer_id, date__range=(start, end))
    units_in = qs.filter(kind="in").aggregate(s=Sum("quantity"))["s"] or ZERO
    units_out = qs.filter(kind="out").aggregate(s=Sum("quantity"))["s"] or ZERO
    shipped = Order.objects.filter(
        entity_id=agr.entity_id, customer_id=agr.customer_id, status="shipped", shipped_on__range=(start, end)
    )
    n_orders = shipped.count()
    n_lines = OrderLine.objects.filter(order__in=shipped, picked_quantity__gt=0).count()
    lines = [
        {
            "label": _("Storage %(a)s → %(b)s (%(n)s pallet-days)") % {"a": start, "b": end, "n": pdays},
            "quantity": pdays,
            "unit_price": agr.pallet_day_rate,
            "tax_rate": 0,
        }
    ]
    if units_in:
        lines.append({"label": _("Handling in"), "quantity": units_in, "unit_price": agr.handling_in_rate})
    if units_out:
        lines.append({"label": _("Handling out"), "quantity": units_out, "unit_price": agr.handling_out_rate})
    services = ZERO
    months = (Decimal((end - start).days + 1) / Decimal(30)).quantize(CENT, ROUND_HALF_UP)
    for t in agr.tariff_lines.all():
        qty = {"order": n_orders, "pick_line": n_lines, "m2_month": t.quantity * months}.get(t.kind)
        if qty:
            lines.append({"label": t.label, "quantity": qty, "unit_price": t.rate})
            services += Decimal(str(qty)) * t.rate
    for v in ValueAddedService.objects.filter(agreement=agr, date__range=(start, end)).select_related("tariff"):
        lines.append({"label": f"{v.tariff.label} ({v.date})", "quantity": v.quantity, "unit_price": v.tariff.rate})
        services += v.quantity * v.tariff.rate
    subtotal = sum((Decimal(str(x["quantity"])) * x["unit_price"] for x in lines), ZERO)
    adjust = max(ZERO, agr.minimum_monthly - subtotal)
    if adjust:
        lines.append({"label": _("Minimum billing adjustment"), "quantity": 1, "unit_price": adjust})
    inv = bill(
        entity_id=agr.entity_id, customer=agr.customer, lines=lines, actor=actor, origin=f"{M}.agreement:{agr.pk}"
    )
    storage = Decimal(pdays) * agr.pallet_day_rate
    BillingStatement.objects.create(
        entity_id=agr.entity_id,
        agreement=agr,
        start=start,
        end=end,
        pallet_days=pdays,
        units_in=units_in,
        units_out=units_out,
        orders=n_orders,
        pick_lines=n_lines,
        storage_amount=storage,
        handling_amount=units_in * agr.handling_in_rate + units_out * agr.handling_out_rate,
        services_amount=services,
        minimum_adjustment=adjust,
        total=inv.total,
        invoice=inv,
        created_by=actor,
    )
    agr.billed_until = end
    agr.save(update_fields=["billed_until"])
    return {
        "invoice": inv.pk,
        "pallet_days": pdays,
        "units_in": str(units_in),
        "units_out": str(units_out),
        "total": str(inv.total),
    }


def validate_agreement(a: StorageAgreement) -> None:
    require(
        not (a.start_date and a.end_date) or a.end_date >= a.start_date,
        "RG06",
        _("The end date is before the start date."),
        "end_date",
    )


# ── Reports and daily task ────────────────────────────────────────────────────────────────────


def inventory(*, entity_id: int, customer_id) -> list[dict]:
    """R01 client stock report by item, lot and location (sent to the client)."""
    return [
        {
            "sku": u.item.sku,
            "location": u.location.code,
            "lot": u.lot,
            "expiry": u.expiry_date,
            "quantity": u.quantity,
            "reserved": u.reserved,
            "hold": u.hold,
        }
        for u in StockUnit.objects.filter(entity_id=entity_id, customer_id=customer_id, quantity__gt=0)
        .select_related("item", "location")
        .order_by("item__sku")
    ]


def occupancy(entity_id: int) -> list[dict]:
    """R03 pallets used / capacity by zone."""
    out: dict[str, list[int]] = {}
    for loc in Location.objects.filter(entity_id=entity_id).select_related("zone"):
        k = loc.zone.name if loc.zone_id else "—"
        acc = out.setdefault(k, [0, 0])
        acc[0] += pallets_at(loc)
        acc[1] += loc.capacity_pallets
    return [
        {"zone": k, "pallets": v[0], "capacity": v[1], "rate": round(100 * v[0] / v[1], 1) if v[1] else 0}
        for k, v in sorted(out.items())
    ]


def count_accuracy(entity_id: int) -> dict:
    """R04 inventory accuracy = lines without difference / counted lines (validated counts)."""
    lines = CountLine.objects.filter(entity_id=entity_id, count__status="validated")
    n = lines.count()
    ok = lines.filter(counted_quantity=F("expected_quantity")).count()
    return {"lines": n, "exact": ok, "accuracy": round(100 * ok / n, 2) if n else None}


def expiring(entity_id=None, on=None) -> list[StockUnit]:
    on = on or _today()
    qs = StockUnit.objects.filter(quantity__gt=0, expiry_date__isnull=False)
    if entity_id:
        qs = qs.filter(entity_id=entity_id)
    return [
        u for u in qs.select_related("item") if (u.expiry_date - on).days <= int(_p("expiry.alert_days", u.entity_id))
    ]


def locations_to_count(entity_id: int, on=None) -> int:
    on = on or _today()
    limit = on - dt.timedelta(days=int(_p("count.cycle_days", entity_id)))
    return (
        Location.objects.filter(entity_id=entity_id, units__quantity__gt=0)
        .exclude(last_counted_on__gte=limit)
        .distinct()
        .count()
    )


def daily(on=None) -> dict:
    """Scheduled task: expiry alerts (N01), expired stock put in quarantine."""
    on = on or _today()
    alerts = expiring(on=on)
    expired = 0
    for u in alerts:
        if u.expiry_date < on and u.hold == "available" and u.reserved == 0:
            StockUnit.objects.filter(pk=u.pk).update(hold="quarantine", hold_reason=_("Expired"))
            expired += 1
        emit(
            "warehousing.stock.expiring",
            payload(u, None, sku=u.item.sku, lot=u.lot, expiry=u.expiry_date.isoformat(), customer_id=u.customer_id),
        )
    return {"expiring": len(alerts), "quarantined": expired}


def discrepancies_open(entity_id: int) -> int:
    return Discrepancy.objects.filter(entity_id=entity_id, status__in=("open", "notified")).count()


def orders_by_status(entity_id: int) -> list[dict]:
    """R05 outbound orders by status."""
    return list(Order.objects.filter(entity_id=entity_id).values("status").annotate(n=Count("id")).order_by())
