"""Module 45 Restaurant: floors and tables, menus, recipes (food cost), orders by table, kitchen screen."""
from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money, qty


class Floor(SectorModel):
    name = models.CharField(_("name"), max_length=60)


class Table(SectorModel):
    floor = models.ForeignKey(Floor, on_delete=models.PROTECT, related_name="tables")
    name = models.CharField(_("name"), max_length=20)
    seats = models.PositiveIntegerField(_("seats"), default=4)
    state = models.CharField(_("state"), max_length=10, default="free",
                             choices=[("free", _("Free")), ("occupied", _("Occupied")), ("reserved", _("Reserved"))])


class KitchenStation(SectorModel):
    name = models.CharField(_("name"), max_length=60, help_text="Cuisine chaude, Bar, Pâtisserie…")


class MenuItem(SectorModel):
    product = models.OneToOneField("omni_products.Product", on_delete=models.PROTECT, related_name="+",
                                   help_text=_("Sold product (service kind: stock is consumed by the recipe)"))
    course = models.CharField(_("course"), max_length=10, default="main",
                              choices=[("starter", _("Starter")), ("main", _("Main")), ("dessert", _("Dessert")),
                                       ("drink", _("Drink"))])
    station = models.ForeignKey(KitchenStation, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    is_available = models.BooleanField(_("available"), default=True)


class RecipeLine(SectorModel):
    item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name="recipe")
    ingredient = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    quantity = qty(_("quantity per portion"))


class RestaurantOrder(SectorModel):
    class State(models.TextChoices):
        OPEN = "open", _("Open")
        PAID = "paid", _("Paid")
        CANCELLED = "cancelled", _("Cancelled")

    table = models.ForeignKey(Table, null=True, blank=True, on_delete=models.PROTECT, related_name="orders")
    covers = models.PositiveIntegerField(_("covers"), default=1)
    waiter = models.CharField(_("waiter"), max_length=80, blank=True)
    takeaway = models.BooleanField(_("takeaway"), default=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.OPEN)
    opened_at = models.DateTimeField(_("opened at"))
    pos_order = models.ForeignKey("omni_pos.PosOrder", null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="+")


class OrderLine(SectorModel):
    class Kitchen(models.TextChoices):
        NEW = "new", _("Not sent")
        SENT = "sent", _("In preparation")
        READY = "ready", _("Ready")
        SERVED = "served", _("Served")
        CANCELLED = "cancelled", _("Cancelled")

    order = models.ForeignKey(RestaurantOrder, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey(MenuItem, on_delete=models.PROTECT, related_name="+")
    quantity = qty(_("quantity"), default=Decimal("1"))
    unit_price = money(_("unit price"))
    notes = models.CharField(_("notes"), max_length=200, blank=True, help_text="Sans piment, bien cuit…")
    kitchen_state = models.CharField(_("kitchen"), max_length=10, choices=Kitchen.choices, default=Kitchen.NEW)
    sent_at = models.DateTimeField(_("sent at"), null=True, blank=True)
    LOCKED = ("kitchen_state", "sent_at", "unit_price")
