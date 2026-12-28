"""Online shop rules.

RG01 — only published listings of the site, of an active product, can go in a cart (1 to 99 each).
RG02 — an order needs a name, an email or a phone, and an address for home delivery; it is at least P03.
RG03 — prices are read from the product when the order is placed (never from the visitor).
RG04 — confirming an order invoices the customer through module 17 (sales); cancelling a confirmed order is refused
       once it is shipped.
"""

from __future__ import annotations

import secrets
from decimal import Decimal

from omni.core.settings import get_setting
from omni.sector import RuleError, assign_number, emit, transition

from .models import Cart, ShopListing, WebOrder, WebOrderLine

S = WebOrder.State
A = "website_shop"


def _p(key, entity_id):
    return get_setting(A, key, entity=entity_id)


def listings(site, collection: str = ""):
    qs = ShopListing.objects.filter(site=site, is_published=True, product__archived_at__isnull=True).select_related(
        "product"
    )
    return qs.filter(collection=collection) if collection else qs


def cart_of(site, token: str | None, create: bool = False) -> Cart | None:
    c = Cart.objects.filter(site=site, token=token).first() if token else None
    if c is None and create:
        c = Cart.objects.create(entity_id=site.entity_id, site=site)
    return c


def add(cart: Cart, listing_id: int, quantity: int = 1) -> Cart:
    li = ShopListing.objects.filter(pk=listing_id, site=cart.site, is_published=True, in_stock=True).first()
    if li is None:
        raise RuleError("RG01", "Ce produit n'est pas disponible.")
    q = int(cart.lines.get(str(li.pk), 0)) + int(quantity)
    if not 0 < q <= 99:
        raise RuleError("RG01", "Quantité entre 1 et 99.")
    cart.lines[str(li.pk)] = q
    cart.save(update_fields=["lines", "updated_at"])
    return cart


def set_quantity(cart: Cart, listing_id: int, quantity: int) -> Cart:
    if int(quantity) <= 0:
        cart.lines.pop(str(listing_id), None)
    elif int(quantity) > 99:
        raise RuleError("RG01", "Quantité entre 1 et 99.")
    else:
        cart.lines[str(listing_id)] = int(quantity)
    cart.save(update_fields=["lines", "updated_at"])
    return cart


def lines(cart: Cart) -> list[dict]:
    if cart is None:
        return []
    items = {
        str(li.pk): li
        for li in ShopListing.objects.filter(pk__in=[int(k) for k in cart.lines], site=cart.site).select_related(
            "product"
        )
    }
    out = []
    for k, q in cart.lines.items():
        li = items.get(k)
        if li is None or not li.is_published:
            continue
        price = li.product.sale_price
        out.append(
            {
                "listing": li,
                "product": li.product,
                "label": li.title or li.product.name,
                "quantity": int(q),
                "unit_price": price,
                "amount": price * int(q),
                "currency": li.product.currency,
            }
        )
    return out


def place_order(
    *,
    cart: Cart,
    name: str,
    email: str = "",
    phone: str = "",
    delivery: str = "pickup",
    address: str = "",
    notes: str = "",
) -> WebOrder:
    rows = lines(cart)
    if not rows:
        raise RuleError("RG02", "Votre panier est vide.")
    if not name.strip() or not (email or phone):
        raise RuleError("RG02", "Indiquez votre nom et un email ou un téléphone.")
    if delivery == "delivery" and not address.strip():
        raise RuleError("RG02", "Indiquez l'adresse de livraison.", "address")
    eid = cart.site.entity_id
    subtotal = sum((r["amount"] for r in rows), Decimal("0"))
    if subtotal < Decimal(str(_p("min_order", eid) or 0)):
        raise RuleError("RG02", f"Commande minimale : {_p('min_order', eid)}.")
    fee = Decimal(str(_p("delivery_fee", eid) or 0)) if delivery == "delivery" else Decimal("0")
    from modules.website.services import contact_for

    customer = contact_for(entity_id=eid, name=name, email=email, phone=phone)
    o = WebOrder(
        entity_id=eid,
        site=cart.site,
        customer=customer,
        name=name.strip()[:200],
        email=email[:254],
        phone=phone[:40],
        delivery=delivery if delivery in ("pickup", "delivery") else "pickup",
        address=address[:300],
        notes=notes[:2000],
        delivery_fee=fee,
        total=subtotal + fee,
        currency=rows[0]["currency"] or "XAF",
        tracking_code=secrets.token_hex(4).upper(),
    )
    assign_number(o, name="website_shop.order", pattern=_p("numbering.pattern", eid))
    o.save()
    for r in rows:
        WebOrderLine.objects.create(
            entity_id=eid,
            order=o,
            product=r["product"],
            label=r["label"],
            quantity=r["quantity"],
            unit_price=r["unit_price"],
        )
    cart.lines = {}
    cart.save(update_fields=["lines", "updated_at"])
    emit("website_shop.order_placed", o, number=o.number, total=str(o.total))
    return o


def confirm(o: WebOrder, *, actor=None, **_):
    """RG04 — invoice through module 17."""
    transition(o, S.CONFIRMED, allowed=(S.PLACED,), action="confirm")
    from omni.vertical import bill

    specs = [
        {"product": li.product, "label": li.label, "quantity": li.quantity, "unit_price": li.unit_price}
        for li in o.lines.select_related("product")
    ]
    if o.delivery_fee:
        specs.append({"label": "Frais de livraison", "quantity": 1, "unit_price": o.delivery_fee})
    o.invoice = bill(
        entity_id=o.entity_id, customer=o.customer, lines=specs, origin=f"website_shop:{o.number}", actor=actor
    )
    o.save()
    emit("website_shop.order_confirmed", o, number=o.number)
    return o


def ship(o: WebOrder, *, actor=None, **_):
    transition(o, S.SHIPPED, allowed=(S.CONFIRMED,), action="ship")
    o.save()
    return o


def deliver(o: WebOrder, *, actor=None, **_):
    transition(o, S.DELIVERED, allowed=(S.CONFIRMED, S.SHIPPED), action="deliver")
    o.save()
    return o


def cancel(o: WebOrder, *, actor=None, **_):
    transition(o, S.CANCELLED, allowed=(S.PLACED, S.CONFIRMED), action="cancel")
    o.save()
    return o


def track(site, number: str, code: str) -> WebOrder | None:
    return WebOrder.objects.filter(site=site, number=number.strip(), tracking_code=code.strip().upper()).first()
