"""Retail add-on of Sales (17), for small shops of every trade: packagings (unit → pack → carton) with their
own price, sales on credit with a limit per customer, pre-orders with a deposit, returns to suppliers."""

from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, money

QTY = dict(max_digits=14, decimal_places=3, default=Decimal("0"))


class Packaging(VModel):
    """A way the product is sold: « paquet de 10 », « carton de 50 », « rame », with its own price and barcode."""

    product = models.ForeignKey("omni_products.Product", on_delete=models.CASCADE, related_name="+")
    name = models.CharField(_("name"), max_length=80)
    units = models.DecimalField(_("base units contained"), max_digits=14, decimal_places=3, default=Decimal("1"))
    sale_price = money("price of the packaging")
    barcode = models.CharField(_("barcode"), max_length=64, blank=True)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["product_id", "units"]
        constraints = [
            models.UniqueConstraint(fields=["product", "name"], name="retail_packaging_name"),
            models.UniqueConstraint(
                fields=["entity", "barcode"], condition=~Q(barcode=""), name="retail_packaging_barcode"
            ),
            models.CheckConstraint(condition=Q(units__gt=0), name="retail_packaging_units"),
        ]

    def __str__(self) -> str:
        return f"{self.product} — {self.name}"


class CustomerCredit(VModel):
    """Credit allowed to a customer (« crédit client », « ardoise »)."""

    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    limit = money("credit limit")
    days = models.PositiveIntegerField(_("payment within (days)"), default=30)
    blocked = models.BooleanField(_("blocked"), default=False)
    notes = models.CharField(_("notes"), max_length=255, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "customer"], name="retail_credit_customer")]


class Preorder(VModel):
    """Item ordered and not yet in stock (a book, a part…), often with a deposit."""

    class Status(models.TextChoices):
        OPEN = "open", _("Ordered")
        ARRIVED = "arrived", _("Arrived, customer told")
        DELIVERED = "delivered", _("Delivered")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("delivered", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    quantity = models.DecimalField(_("quantity"), max_digits=14, decimal_places=3, default=Decimal("1"))
    unit_price = money("agreed unit price")
    deposit = money("deposit paid")
    expected_on = models.DateField(_("expected on"), null=True, blank=True)
    invoice_id = models.PositiveBigIntegerField(null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["-id"]


class SupplierReturn(VModel):
    """Goods sent back to a supplier (unsold, damaged, wrong delivery), awaiting its credit note."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SENT = "sent", _("Sent (stock out)")
        CREDITED = "credited", _("Credit note received")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("credited", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    supplier = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    quantity = models.DecimalField(_("quantity"), **QTY)
    unit_cost = money("unit cost")
    reason = models.CharField(
        _("reason"),
        max_length=12,
        default="unsold",
        choices=[
            ("unsold", _("Unsold (sale or return)")),
            ("damaged", _("Damaged")),
            ("wrong", _("Wrong delivery")),
            ("other", _("Other")),
        ],
    )
    credit_reference = models.CharField(_("supplier credit note"), max_length=80, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["-id"]
