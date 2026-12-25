"""Module 18 Achats: purchase orders to suppliers, partial receptions into stock."""
from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money, qty


class PurchaseOrder(SectorModel):
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        CONFIRMED = "confirmed", _("Confirmed")
        PARTIAL = "partial", _("Partially received")
        RECEIVED = "received", _("Received")
        CANCELLED = "cancelled", _("Cancelled")

    number = models.CharField(_("number"), max_length=40, blank=True)
    supplier = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.DRAFT)
    date = models.DateField(_("date"))
    expected_date = models.DateField(_("expected date"), null=True, blank=True)
    currency = models.CharField(_("currency"), max_length=3)
    warehouse = models.ForeignKey("omni_stock.Warehouse", null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="+")
    origin = models.CharField(_("origin"), max_length=120, blank=True)
    total = money(_("total"), editable=False)


class PurchaseLine(SectorModel):
    order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey("omni_products.Product", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")
    label = models.CharField(_("label"), max_length=255)
    quantity = qty(_("quantity"), default=Decimal("1"))
    unit_price = money(_("unit price"))
    received = qty(_("received"), editable=False)


class SupplierPrice(SectorModel):
    supplier = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    price = money(_("price"))
    lead_days = models.PositiveIntegerField(_("lead time (days)"), default=7)
    minimum_quantity = qty(_("minimum quantity"), default=Decimal("1"))
