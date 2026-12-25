"""Add-on sales_pricelists: RG01 customer's list, else the default list; RG02 article line beats an all-articles
line, highest threshold reached wins; RG03 only lines at catalogue price and without discount are priced;
RG04 validity dates; RG05 one list per customer."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone

from omni.core.activation import is_enabled

from .models import Assignment, Item, PriceList

NAME = "sales_pricelists"
Z = Decimal("0")


def list_for(entity_id: int, customer_id, on: dt.date | None = None) -> PriceList | None:
    on = on or timezone.localdate()
    valid = (
        Q(active=True)
        & (Q(valid_from__isnull=True) | Q(valid_from__lte=on))
        & (Q(valid_to__isnull=True) | Q(valid_to__gte=on))
    )
    if customer_id:
        a = (
            Assignment.objects.filter(customer_id=customer_id, pricelist__entity_id=entity_id)
            .select_related("pricelist")
            .first()
        )
        if a and PriceList.objects.filter(valid, pk=a.pricelist_id).exists():
            return a.pricelist
    return PriceList.objects.filter(valid, entity_id=entity_id, is_default=True).first()


def rule_for(pl: PriceList, product, quantity) -> Item | None:
    reached = pl.items.filter(min_quantity__lte=Decimal(quantity)).order_by("-min_quantity")
    return reached.filter(product=product).first() or reached.filter(product__isnull=True).first()


def price(entity_id: int, customer_id, product, quantity, on=None) -> dict:
    base = Decimal(product.sale_price or 0)
    pl = list_for(entity_id, customer_id, on)
    item = rule_for(pl, product, quantity) if pl else None
    unit = item.price if item and item.price is not None else base
    disc = item.discount_percent if item else Z
    return {
        "list": pl.name if pl else "",
        "unit_price": unit,
        "discount_percent": disc,
        "base": base,
        "net": (unit * (1 - disc / 100)).quantize(Decimal("0.01")),
    }


def on_line_save(sender, instance, raw=False, **kw) -> None:
    line = instance
    if raw or line.pk or not line.product_id or not is_enabled(NAME, line.entity_id):
        return
    doc = line.document
    if doc.state != "draft" or doc.kind == "credit_note":
        return
    if Decimal(line.unit_price) != Decimal(line.product.sale_price or 0) or Decimal(line.discount_percent):
        return  # RG03 — a price typed by hand is kept
    p = price(line.entity_id, doc.customer_id, line.product, line.quantity, on=doc.date)
    line.unit_price, line.discount_percent = p["unit_price"], p["discount_percent"]


def _dec(v, field, errors, default=None):
    if v in (None, ""):
        return default
    try:
        return Decimal(str(v).replace(",", "."))
    except ArithmeticError:
        errors[field] = ["Nombre invalide."]
        return default


def save_list(*, entity_id: int, data: dict) -> PriceList:
    name = (data.get("name") or "").strip()
    if not name:
        raise ValidationError({"name": ["Nom obligatoire."]})
    default = data.get("is_default") in (True, "true", "on")
    if default:
        PriceList.objects.filter(entity_id=entity_id, is_default=True).update(is_default=False)
    return PriceList.objects.create(
        entity_id=entity_id,
        name=name[:120],
        is_default=default,
        valid_from=data.get("valid_from") or None,
        valid_to=data.get("valid_to") or None,
    )


def add_item(pl: PriceList, data: dict) -> Item:
    from modules.products.models import Product

    errors: dict = {}
    product = None
    if data.get("product"):
        product = Product.objects.filter(pk=data["product"], entity_id=pl.entity_id).first()
        if product is None:
            errors["product"] = ["Article inconnu."]
    mq = _dec(data.get("min_quantity"), "min_quantity", errors, Decimal("1"))
    pr = _dec(data.get("price"), "price", errors)
    dc = _dec(data.get("discount_percent"), "discount_percent", errors, Z)
    if pr is None and not dc:
        errors["price"] = ["Indiquez un prix ou une remise."]
    if dc is not None and not Z <= dc <= 100:
        errors["discount_percent"] = ["Remise entre 0 et 100 %."]
    if errors:
        raise ValidationError(errors)
    return Item.objects.create(pricelist=pl, product=product, min_quantity=mq, price=pr, discount_percent=dc)


def assign(pl: PriceList, customer_ids: list) -> int:
    from modules.contacts.models import Contact

    n = 0
    for c in Contact.objects.filter(pk__in=customer_ids, entity_id=pl.entity_id):
        Assignment.objects.update_or_create(customer=c, defaults={"pricelist": pl})
        n += 1
    return n


def rows(entity_id: int) -> list[dict]:
    out = []
    for pl in PriceList.objects.filter(entity_id=entity_id).prefetch_related("items__product", "assignments__customer"):
        out.append(
            {
                "id": pl.pk,
                "name": pl.name,
                "is_default": pl.is_default,
                "active": pl.active,
                "valid_from": pl.valid_from and pl.valid_from.isoformat(),
                "valid_to": pl.valid_to and pl.valid_to.isoformat(),
                "items": [
                    {
                        "id": i.pk,
                        "product": str(i.product) if i.product_id else "Tous les articles",
                        "min_quantity": format(i.min_quantity.normalize(), "f"),
                        "price": str(i.price) if i.price is not None else "",
                        "discount_percent": format(i.discount_percent.normalize(), "f"),
                    }
                    for i in pl.items.all()
                ],
                "customers": [{"id": str(a.customer_id), "name": a.customer.name} for a in pl.assignments.all()],
            }
        )
    return out


def options(entity_id: int) -> dict:
    from modules.contacts.models import Contact
    from modules.products.models import Product

    return {
        "products": [
            {"id": str(p.pk), "name": f"{p.code} {p.name}"}
            for p in Product.objects.filter(entity_id=entity_id).order_by("code")[:500]
        ],
        "customers": [
            {"id": str(c.pk), "name": c.name}
            for c in Contact.objects.filter(entity_id=entity_id).order_by("name")[:500]
        ],
    }
