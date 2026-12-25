"""Module 60 Agence de voyage: customer files (dossiers), travellers, bookings (flight, hotel, transfer,
visa, insurance) with supplier cost and selling price, package templates, issued tickets."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class TravelPackage(SectorModel):
    name = models.CharField(_("name"), max_length=150, help_text="Omra 15 jours, Dubaï 5 nuits…")
    destination = models.CharField(_("destination"), max_length=100)
    nights = models.PositiveIntegerField(_("nights"))
    price_per_person = money(_("price per person"))
    components = models.JSONField(_("components"), default=list,
                                  help_text='[{"kind": "flight", "label": "...", "cost": 0, "price": 0}]')


class TravelFile(SectorModel):
    class State(models.TextChoices):
        QUOTE = "quote", _("Quote")
        CONFIRMED = "confirmed", _("Confirmed")
        TRAVELLED = "travelled", _("Travelled")
        CANCELLED = "cancelled", _("Cancelled")

    number = models.CharField(_("number"), max_length=40, blank=True)
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    destination = models.CharField(_("destination"), max_length=100)
    departure_date = models.DateField(_("departure"))
    return_date = models.DateField(_("return"), null=True, blank=True)
    travellers = models.ManyToManyField("omni_contacts.Contact", blank=True, related_name="+")
    package = models.ForeignKey(TravelPackage, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.QUOTE)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")


class TravelBooking(SectorModel):
    file = models.ForeignKey(TravelFile, on_delete=models.CASCADE, related_name="bookings")
    kind = models.CharField(_("kind"), max_length=10,
                            choices=[("flight", _("Flight")), ("hotel", _("Hotel")), ("transfer", _("Transfer")),
                                     ("visa", _("Visa")), ("insurance", _("Insurance")), ("other", _("Other"))])
    label = models.CharField(_("label"), max_length=200)
    supplier = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="+")
    reference = models.CharField(_("supplier reference / PNR"), max_length=40, blank=True)
    start_date = models.DateField(_("from"), null=True, blank=True)
    cost = money(_("supplier cost"))
    price = money(_("selling price"))
    ticket_number = models.CharField(_("ticket number"), max_length=20, blank=True)
    purchase_order = models.ForeignKey("omni_purchases.PurchaseOrder", null=True, blank=True,
                                       on_delete=models.PROTECT, related_name="+")
    LOCKED = ("purchase_order",)
