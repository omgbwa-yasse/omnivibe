"""RG01 a packaging holds a positive number of base units; its price defaults to units × unit price less the
packaging discount (P01); RG02 a quick sale converts packagings into base units (stock) and keeps the
packaging price; RG03 a sale on credit is refused beyond the customer's limit (outstanding + new sale), or when
the customer is blocked; without credit account, a sale on credit is refused unless P02; RG04 pre-order: the
deposit cannot exceed the price, delivery invoices the order and deducts the deposit; RG05 supplier return:
stock goes out when sent, quantity not above stock; RG06 overdue credit customers (reminders)."""

from __future__ import annotations

import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import assign_number, require, stock_move

from .models import CustomerCredit, Packaging, Preorder, SupplierReturn

M = "sales_retail"
ZERO = Decimal("0")
CENT = Decimal("0.01")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def validate_packaging(pk: Packaging) -> None:
    require(pk.units > ZERO, "RG01", _("A packaging contains at least one unit."), "units")
    if not pk.sale_price:
        discount = Decimal(str(_p("packaging.default_discount", pk.entity_id) or 0))
        pk.sale_price = (pk.units * pk.product.sale_price * (1 - discount / 100)).quantize(CENT, ROUND_HALF_UP)


def find(entity_id: int, code: str):
    """Scan: a packaging barcode, a product barcode or a product code → (product, packaging or None)."""
    from modules.products.models import Product

    pk = Packaging.objects.filter(entity_id=entity_id, barcode=code, is_active=True).select_related("product").first()
    if pk:
        return pk.product, pk
    prod = (
        Product.objects.filter(entity_id=entity_id, archived_at__isnull=True).filter(barcode=code).first()
        or Product.objects.filter(entity_id=entity_id, code=code).first()
    )
    return prod, None


def outstanding(entity, customer) -> Decimal:
    from modules.sales import services as sales

    return sales.outstanding(entity, customer)


def check_credit(entity, customer, amount: Decimal) -> None:
    """RG03 credit limit."""
    acc = CustomerCredit.objects.filter(entity=entity, customer=customer).first()
    if acc is None:
        require(bool(_p("credit.allow_without_account", entity.pk)), "RG03", _("This customer has no credit account."))
        return
    require(not acc.blocked, "RG03", _("Credit is blocked for this customer."))
    total = outstanding(entity, customer) + amount
    require(
        total <= acc.limit,
        "RG03",
        _("Credit limit exceeded: %(t)s for a limit of %(l)s.") % {"t": total.quantize(CENT), "l": acc.limit},
    )


@transaction.atomic
def quick_sale(
    *, actor, entity, items: list[dict], customer=None, paid=None, method: str = "cash", origin: str = "retail"
):
    """A02 counter sale. items: [{"product" | "code", "packaging"?, "quantity"}]. `paid` None = paid in full;
    less than the total = the rest on credit (RG03)."""
    from modules.sales import services as sales

    ensure_perm(actor, "sales.operate", entity_id=entity.pk)
    lines = []
    for it in items:
        product, pack = it.get("product"), it.get("packaging")
        if it.get("code"):
            product, pack = find(entity.pk, it["code"])
            require(product is not None, "RG02", _("Unknown code: ") + it["code"])
        qty = Decimal(str(it.get("quantity", 1)))
        require(qty > ZERO, "RG02", _("The quantity must be positive."))
        if pack:
            lines.append(
                {
                    "product": product,
                    "label": f"{product.name} — {pack.name} × {qty}",
                    "quantity": qty * pack.units,
                    "unit_price": (pack.sale_price / pack.units),
                }
            )
        else:
            lines.append({"product": product, "quantity": qty})
    total = sum((Decimal(str(ln.get("unit_price", ln["product"].sale_price))) * ln["quantity"] for ln in lines), ZERO)
    paid = total if paid is None else Decimal(str(paid))
    if paid < total:
        require(customer is not None, "RG03", _("A sale on credit needs a customer."))
        check_credit(entity, customer, total - paid)
    inv = sales.create_invoice(entity=entity, customer=customer, lines=lines, origin=origin, actor=actor)
    if paid > ZERO:
        sales.register_payment(inv, amount=min(paid, inv.balance), method=method, actor=actor)
    return inv


def credit_situation(acc: CustomerCredit, actor=None, data=None) -> dict:
    out = outstanding(acc.entity, acc.customer)
    return {
        "customer": str(acc.customer),
        "limit": str(acc.limit),
        "outstanding": str(out),
        "available": str(acc.limit - out),
        "blocked": acc.blocked,
    }


def overdue_customers(*, entity_id: int) -> list[dict]:
    """RG06 customers with overdue invoices, oldest first (reminder list, SMS through notifications)."""
    from modules.sales.models import SalesDocument

    today = timezone.localdate()
    rows: dict = {}
    for d in SalesDocument.objects.filter(
        entity_id=entity_id, kind="invoice", state__in=["posted", "partial"], due_date__lt=today, customer__isnull=False
    ).select_related("customer"):
        r = rows.setdefault(d.customer_id, {"customer": str(d.customer), "amount": ZERO, "oldest": d.due_date})
        r["amount"] += d.balance
        r["oldest"] = min(r["oldest"], d.due_date)
    return sorted(
        (
            {"customer": r["customer"], "amount": str(r["amount"]), "days": (today - r["oldest"]).days}
            for r in rows.values()
        ),
        key=lambda r: -r["days"],
    )


# ── Pre-orders ───────────────────────────────────────────────────────────────────────────────


def validate_preorder(po: Preorder) -> None:
    if not po.unit_price:
        po.unit_price = po.product.sale_price
    require(po.quantity > ZERO, "RG04", _("The quantity must be positive."), "quantity")
    require(po.deposit <= po.unit_price * po.quantity, "RG04", _("The deposit exceeds the price."), "deposit")
    minimum = Decimal(str(_p("preorder.min_deposit_percent", po.entity_id) or 0))
    require(
        po.deposit >= (po.unit_price * po.quantity * minimum / 100).quantize(CENT),
        "RG04",
        _("The deposit must be at least %(p)s %% of the price.") % {"p": minimum},
        "deposit",
    )
    if not po.pk:
        assign_number(po, module=M, setting="numbering.preorder_pattern", name="preorder")


def effect_deliver(po: Preorder, actor, data) -> None:
    """RG04 delivery invoices the pre-order; the deposit is recorded as a first payment."""
    from modules.sales import services as sales

    inv = sales.create_invoice(
        entity=po.entity,
        customer=po.customer,
        origin=f"preorder:{po.number}",
        actor=actor,
        lines=[{"product": po.product, "quantity": po.quantity, "unit_price": po.unit_price}],
    )
    if po.deposit:
        sales.register_payment(
            inv, amount=min(po.deposit, inv.balance), method="deposit", reference=po.number, actor=actor
        )
    po.invoice_id = inv.pk


# ── Supplier returns ─────────────────────────────────────────────────────────────────────────


def validate_return(r: SupplierReturn) -> None:
    require(r.quantity > ZERO, "RG05", _("The quantity must be positive."), "quantity")
    if not r.unit_cost:
        r.unit_cost = Decimal(r.product.purchase_price or 0)
    if not r.pk:
        assign_number(r, module=M, setting="numbering.return_pattern", name="return")


def guard_send(r: SupplierReturn, actor, data) -> None:
    """RG05 the goods leave the stock (refused when not enough, module 19)."""
    stock_move(
        entity_id=r.entity_id,
        product=r.product,
        quantity=r.quantity,
        kind="issue",
        reference=f"supplier_return:{r.number}",
        actor=actor,
    )


def guard_credit(r: SupplierReturn, actor, data) -> None:
    ref = (data.get("credit_reference") or r.credit_reference or "").strip()
    require(bool(ref), "RG05", _("Give the reference of the supplier's credit note."))
    r.credit_reference = ref


def ageing_date(days: int) -> dt.date:
    return timezone.localdate() - dt.timedelta(days=days)
