"""Module 90 Grossiste / distribution: customer price lists, sales reps, delivery rounds (tours) with a
van stock, sales on tour, customer returns."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money, qty


class PriceList(SectorModel):
    name = models.CharField(_("name"), max_length=80)
    customers = models.ManyToManyField("omni_contacts.Contact", blank=True, related_name="+")
    default_discount = models.DecimalField(_("default discount %"), max_digits=5, decimal_places=2, default=0)


class PriceListItem(SectorModel):
    price_list = models.ForeignKey(PriceList, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    price = money(_("price"))
    min_quantity = qty(_("from quantity"), default=1)


class SalesRep(SectorModel):
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    commission_percent = models.DecimalField(_("commission %"), max_digits=5, decimal_places=2, default=0)
    van = models.ForeignKey("omni_stock.Warehouse", null=True, blank=True, on_delete=models.PROTECT,
                            related_name="+")


class Route(SectorModel):
    name = models.CharField(_("name"), max_length=80)
    weekday = models.PositiveSmallIntegerField(_("weekday"), null=True, blank=True)
    customers = models.ManyToManyField("omni_contacts.Contact", blank=True, related_name="+")


class Tour(SectorModel):
    route = models.ForeignKey(Route, on_delete=models.PROTECT, related_name="tours")
    rep = models.ForeignKey(SalesRep, on_delete=models.PROTECT, related_name="tours")
    date = models.DateField(_("date"))
    state = models.CharField(_("state"), max_length=10, default="planned",
                             choices=[("planned", _("Planned")), ("loaded", _("On the road")),
                                      ("closed", _("Closed"))])
    loaded = models.JSONField(_("loaded"), default=dict, editable=False)
    sold_amount = money(_("sold"), editable=False)
    collected = money(_("cash collected"), editable=False)


class CustomerReturn(SectorModel):
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    invoice = models.ForeignKey("omni_sales.SalesDocument", on_delete=models.PROTECT, related_name="+")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    quantity = qty(_("quantity"))
    reason = models.CharField(_("reason"), max_length=12,
                              choices=[("damaged", _("Damaged")), ("expired", _("Expired")),
                                       ("error", _("Order error")), ("unsold", _("Unsold"))])
    resellable = models.BooleanField(_("back to stock"), default=True)
    state = models.CharField(_("state"), max_length=10, default="pending",
                             choices=[("pending", _("Pending")), ("accepted", _("Accepted")),
                                      ("refused", _("Refused"))])
    credit_note = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+")
