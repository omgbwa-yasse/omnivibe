"""Online restaurant rules.

RG01 — only available menu items can be ordered (1 to 50 each); prices come from the product (never the visitor).
RG02 — an order or a booking is at least P03 minutes ahead; a booking is 1 to P02 covers.
RG03 — accepting an order opens a takeaway order of module 61 Restaurant, adds the lines and sends them to the kitchen.
RG04 — a delivery needs an address and adds P04.
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.utils import timezone

from modules.restaurant import services as resto
from modules.restaurant.models import MenuItem
from omni.core.settings import get_setting
from omni.sector import RuleError, assign_number, emit, transition

from .models import FoodOrder, TableBooking

A = "website_restaurant"


def _p(key, entity_id):
    return get_setting(A, key, entity=entity_id)


def menu(entity_id: int):
    return (
        MenuItem.objects.filter(entity_id=entity_id, is_available=True, product__archived_at__isnull=True)
        .select_related("product")
        .order_by("course", "product__name")
    )


def _when(entity_id: int, raw: str) -> dt.datetime | None:
    if not raw:
        return None
    try:
        when = dt.datetime.fromisoformat(raw)
    except ValueError:
        raise RuleError("RG02", "Date et heure invalides.", "start") from None
    if timezone.is_naive(when):
        when = timezone.make_aware(when)
    if when < timezone.now() + dt.timedelta(minutes=int(_p("min_notice_minutes", entity_id) or 0)):
        raise RuleError("RG02", "Choisissez une heure plus tardive.", "start")
    return when


def place_order(
    *,
    site,
    quantities: dict,
    name: str,
    phone: str,
    mode: str = "pickup",
    address: str = "",
    wanted_at: str = "",
    notes: str = "",
) -> FoodOrder:
    eid = site.entity_id
    items = {str(m.pk): m for m in menu(eid)}
    lines = []
    for k, q in quantities.items():
        q = int(q or 0)
        if q <= 0:
            continue
        m = items.get(str(k))
        if m is None or q > 50:
            raise RuleError("RG01", "Plat indisponible ou quantité trop grande.")
        lines.append({"item": m.pk, "label": m.product.name, "quantity": q, "unit_price": str(m.product.sale_price)})
    if not lines:
        raise RuleError("RG01", "Choisissez au moins un plat.")
    if not name.strip() or not phone.strip():
        raise RuleError("RG02", "Indiquez votre nom et votre téléphone.")
    if mode == "delivery" and not address.strip():
        raise RuleError("RG04", "Indiquez l'adresse de livraison.", "address")
    fee = Decimal(str(_p("delivery_fee", eid) or 0)) if mode == "delivery" else Decimal("0")
    from modules.website.services import contact_for

    o = FoodOrder(
        entity_id=eid,
        site=site,
        customer=contact_for(entity_id=eid, name=name, phone=phone),
        name=name[:200],
        phone=phone[:40],
        mode="delivery" if mode == "delivery" else "pickup",
        address=address[:300],
        wanted_at=_when(eid, wanted_at),
        items=lines,
        notes=notes[:2000],
        delivery_fee=fee,
        total=sum((Decimal(x["unit_price"]) * x["quantity"] for x in lines), Decimal("0")) + fee,
    )
    assign_number(o, name="website_restaurant.order", pattern=_p("numbering.pattern", eid))
    o.save()
    emit("website_restaurant.order_placed", o, number=o.number)
    return o


def accept(o: FoodOrder, *, actor=None, **_):
    """RG03 — into the kitchen of module 61."""
    transition(o, FoodOrder.State.ACCEPTED, allowed=(FoodOrder.State.PLACED,), action="accept")
    ro = resto.open_order(entity=o.entity, table=None, covers=1, waiter=f"Web {o.number}", actor=actor)
    resto.add_items(
        ro,
        items=[
            {"item": x["item"], "quantity": x["quantity"], "notes": o.notes[:200] if i == 0 else ""}
            for i, x in enumerate(o.items)
        ],
        actor=actor,
    )
    resto.send_to_kitchen(ro, actor=actor)
    o.restaurant_order = ro
    o.save()
    return o


def refuse(o: FoodOrder, *, actor=None, reason: str = "", **_):
    transition(o, FoodOrder.State.REFUSED, allowed=(FoodOrder.State.PLACED,), action="refuse")
    o.refusal_reason = reason[:200]
    o.save()
    return o


def done(o: FoodOrder, *, actor=None, **_):
    transition(o, FoodOrder.State.DONE, allowed=(FoodOrder.State.ACCEPTED,), action="done")
    o.save()
    return o


def request_booking(*, site, name: str, phone: str, start: str, covers: int, notes: str = "") -> TableBooking:
    eid = site.entity_id
    covers = int(covers or 0)
    if not 1 <= covers <= int(_p("max_covers", eid) or 12):
        raise RuleError("RG02", f"De 1 à {_p('max_covers', eid)} couverts ; au-delà, appelez-nous.", "covers")
    if not name.strip() or not phone.strip():
        raise RuleError("RG02", "Indiquez votre nom et votre téléphone.")
    when = _when(eid, start)
    if when is None:
        raise RuleError("RG02", "Choisissez une date et une heure.", "start")
    from modules.website.services import contact_for

    b = TableBooking.objects.create(
        entity_id=eid,
        site=site,
        customer=contact_for(entity_id=eid, name=name, phone=phone),
        name=name[:200],
        phone=phone[:40],
        start=when,
        covers=covers,
        notes=notes[:1000],
    )
    emit("website_restaurant.booking_requested", b)
    return b


def confirm_booking(b: TableBooking, *, actor=None, table: int | None = None, **_):
    transition(b, TableBooking.State.CONFIRMED, allowed=(TableBooking.State.REQUESTED,), action="confirm")
    if table:
        b.table_id = int(table)
    b.save()
    return b


def decline_booking(b: TableBooking, *, actor=None, **_):
    transition(
        b,
        TableBooking.State.DECLINED,
        allowed=(TableBooking.State.REQUESTED, TableBooking.State.CONFIRMED),
        action="decline",
    )
    b.save()
    return b


def seat(b: TableBooking, *, actor=None, **_):
    transition(b, TableBooking.State.SEATED, allowed=(TableBooking.State.CONFIRMED,), action="seat")
    b.save()
    return b


def no_show(b: TableBooking, *, actor=None, **_):
    transition(b, TableBooking.State.NO_SHOW, allowed=(TableBooking.State.CONFIRMED,), action="no_show")
    b.save()
    return b
