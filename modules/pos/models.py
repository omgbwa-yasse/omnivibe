"""Module 20 Point de vente: registers, cash sessions, tickets, payments by method."""
from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money, qty


class PosRegister(SectorModel):
    name = models.CharField(_("name"), max_length=80)
    warehouse = models.ForeignKey("omni_stock.Warehouse", null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="+")
    is_active = models.BooleanField(_("active"), default=True)


class PosSession(SectorModel):
    register = models.ForeignKey(PosRegister, on_delete=models.PROTECT, related_name="sessions")
    state = models.CharField(_("state"), max_length=10, default="open",
                             choices=[("open", _("Open")), ("closed", _("Closed"))])
    opened_at = models.DateTimeField(_("opened at"))
    closed_at = models.DateTimeField(_("closed at"), null=True, blank=True)
    opening_cash = money(_("opening cash"))
    expected_cash = money(_("expected cash"), editable=False)
    counted_cash = money(_("counted cash"), null=True, blank=True)
    difference = models.DecimalField(_("difference"), max_digits=14, decimal_places=2, default=Decimal("0"),
                                     editable=False)


class PosOrder(SectorModel):
    session = models.ForeignKey(PosSession, on_delete=models.PROTECT, related_name="orders")
    number = models.CharField(_("ticket number"), max_length=40, blank=True)
    customer = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="+")
    total = money(_("total"))
    change = money(_("change given"))
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")
    origin = models.CharField(_("origin"), max_length=120, blank=True)
    state = models.CharField(_("state"), max_length=10, default="paid",
                             choices=[("paid", _("Paid")), ("refunded", _("Refunded"))])


class PosOrderLine(SectorModel):
    order = models.ForeignKey(PosOrder, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey("omni_products.Product", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")
    label = models.CharField(_("label"), max_length=255)
    quantity = qty(_("quantity"), default=Decimal("1"))
    unit_price = money(_("unit price"))
    discount_percent = models.DecimalField(_("discount %"), max_digits=5, decimal_places=2, default=Decimal("0"))


class PosPayment(SectorModel):
    order = models.ForeignKey(PosOrder, on_delete=models.CASCADE, related_name="payments")
    method = models.CharField(_("method"), max_length=20, default="cash",
                              choices=[("cash", _("Cash")), ("card", _("Card")), ("mobile", _("Mobile money")),
                                       ("credit", _("Customer credit")), ("voucher", _("Voucher"))])
    amount = money(_("amount"))
