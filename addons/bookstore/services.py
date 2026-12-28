"""RG01 ISBN-10 or ISBN-13 with a valid check digit, stored as ISBN-13 without hyphens; the product code and
barcode default to it; RG02 a school list sells only once published; RG03 selling a list (kits × quantities,
optional items only when asked, items out of stock reported) goes through the counter sale of Retail sales."""

from __future__ import annotations

from decimal import Decimal

from django.utils.translation import gettext as _

from omni.vertical import require

from .models import Book, SchoolList

M = "bookstore"


def normalize_isbn(raw: str) -> str:
    digits = raw.replace("-", "").replace(" ", "").upper()
    if len(digits) == 10:
        require(digits[:9].isdigit() and (digits[9].isdigit() or digits[9] == "X"), "RG01", _("Invalid ISBN."), "isbn")
        total = sum((10 - i) * (10 if c == "X" else int(c)) for i, c in enumerate(digits))
        require(total % 11 == 0, "RG01", _("Wrong ISBN check digit."), "isbn")
        core = "978" + digits[:9]
        check = (10 - sum((1 if i % 2 == 0 else 3) * int(c) for i, c in enumerate(core)) % 10) % 10
        return core + str(check)
    require(len(digits) == 13 and digits.isdigit(), "RG01", _("An ISBN has 10 or 13 digits."), "isbn")
    check = (10 - sum((1 if i % 2 == 0 else 3) * int(c) for i, c in enumerate(digits[:12])) % 10) % 10
    require(check == int(digits[12]), "RG01", _("Wrong ISBN check digit."), "isbn")
    return digits


def validate_book(b: Book) -> None:
    if b.isbn:
        b.isbn = normalize_isbn(b.isbn)
        p = b.product
        if not p.barcode:
            type(p).objects.filter(pk=p.pk).update(barcode=b.isbn)
    if not b.title:
        b.title = b.product.name


def by_isbn(entity_id: int, isbn: str) -> Book | None:
    return Book.objects.filter(entity_id=entity_id, isbn=normalize_isbn(isbn)).select_related("product").first()


def list_total(sl: SchoolList, actor=None, data=None) -> dict:
    """R01 price of the list (required items, then with the optional ones)."""
    req = opt = Decimal("0")
    rows = []
    for it in sl.items.select_related("product", "packaging"):
        price = (it.packaging.sale_price if it.packaging_id else it.product.sale_price) * it.quantity
        rows.append(
            {
                "item": str(it.product),
                "packaging": it.packaging.name if it.packaging_id else None,
                "quantity": str(it.quantity),
                "amount": str(price),
                "optional": it.optional,
            }
        )
        opt += price
        if not it.optional:
            req += price
    c = Decimal("0.01")
    return {"list": str(sl), "items": rows, "required": str(req.quantize(c)), "with_optional": str(opt.quantize(c))}


def sell_list(sl: SchoolList, actor, data) -> dict:
    """A03 sell the list: `kits` copies, `with_optional`, `customer_id`, `paid` (None = paid in full)."""
    from addons.sales_retail.services import quick_sale
    from modules.stock.services import available

    require(sl.status == "published", "RG02", _("The list is not published."))
    kits = Decimal(str(data.get("kits", 1)))
    require(kits > 0, "RG03", _("Give the number of kits."))
    customer = None
    if data.get("customer_id"):
        from modules.contacts.models import Contact

        customer = Contact.objects.get(pk=data["customer_id"], entity_id=sl.entity_id)
    items, missing = [], []
    for it in sl.items.select_related("product", "packaging"):
        if it.optional and not data.get("with_optional"):
            continue
        qty = it.quantity * kits
        units = qty * (it.packaging.units if it.packaging_id else 1)
        if it.product.kind == "product" and available(it.product) < units:
            missing.append(str(it.product))
            if data.get("skip_missing"):
                continue
        items.append({"product": it.product, "packaging": it.packaging, "quantity": qty})
    require(not missing or data.get("skip_missing"), "RG03", _("Out of stock: ") + ", ".join(missing))
    inv = quick_sale(
        actor=actor,
        entity=sl.entity,
        items=items,
        customer=customer,
        paid=data.get("paid"),
        method=data.get("method", "cash"),
        origin=f"school_list:{sl.pk}",
    )
    return {"invoice_id": inv.pk, "number": inv.number, "total": str(inv.total), "missing": missing}
