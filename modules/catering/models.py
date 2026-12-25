"""Module 94 Traiteur: event quotes per guest, menus, equipment rental (plates, tents…) with availability,
production sheet, delivery and return of equipment."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money, qty


class Equipment(SectorModel):
    name = models.CharField(_("name"), max_length=100)
    quantity_owned = models.PositiveIntegerField(_("quantity owned"))
    rental_price = money(_("rental price per unit"))
    replacement_price = money(_("replacement price per unit"))


class EventQuote(SectorModel):
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        ACCEPTED = "accepted", _("Accepted")
        DELIVERED = "delivered", _("Delivered")
        CLOSED = "closed", _("Closed")
        CANCELLED = "cancelled", _("Cancelled")

    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    event_name = models.CharField(_("event"), max_length=150)
    event_date = models.DateField(_("event date"))
    address = models.CharField(_("venue address"), max_length=255)
    guests = models.PositiveIntegerField(_("guests"))
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.DRAFT)
    deposit_percent = models.DecimalField(_("deposit %"), max_digits=5, decimal_places=2, default=50)
    total = money(_("total"), editable=False)
    sales_quote = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+")
    deposit_invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True,
                                        on_delete=models.PROTECT, related_name="+")
    LOCKED = ("sales_quote", "deposit_invoice")


class QuoteMenuLine(SectorModel):
    quote = models.ForeignKey(EventQuote, on_delete=models.CASCADE, related_name="menu")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    per_guest = qty(_("portions per guest"), default=1)
    unit_price = money(_("price per portion"))


class EquipmentBooking(SectorModel):
    quote = models.ForeignKey(EventQuote, on_delete=models.CASCADE, related_name="equipment")
    equipment = models.ForeignKey(Equipment, on_delete=models.PROTECT, related_name="bookings")
    quantity = models.PositiveIntegerField(_("quantity"))
    returned = models.PositiveIntegerField(_("returned"), default=0)
    LOCKED = ("returned",)
