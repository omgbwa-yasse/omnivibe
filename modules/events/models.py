"""Module 59 Événementiel: events, ticket types with quotas, tickets with unique codes and check-in,
vendors (prestataires) and rental items."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class Event(SectorModel):
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PUBLISHED = "published", _("On sale")
        CLOSED = "closed", _("Closed")
        CANCELLED = "cancelled", _("Cancelled")

    name = models.CharField(_("name"), max_length=200)
    venue = models.CharField(_("venue"), max_length=200)
    start = models.DateTimeField(_("start"))
    end = models.DateTimeField(_("end"))
    capacity = models.PositiveIntegerField(_("capacity"))
    organiser = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="+")
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.DRAFT)
    budget = money(_("budget"))


class TicketType(SectorModel):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="ticket_types")
    name = models.CharField(_("name"), max_length=60, help_text="Standard, VIP, Étudiant…")
    price = money(_("price"))
    quota = models.PositiveIntegerField(_("quota"))
    sale_start = models.DateTimeField(_("sale start"), null=True, blank=True)
    sale_end = models.DateTimeField(_("sale end"), null=True, blank=True)


class Ticket(SectorModel):
    ticket_type = models.ForeignKey(TicketType, on_delete=models.PROTECT, related_name="tickets")
    holder = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                               related_name="+")
    code = models.CharField(_("code"), max_length=32, unique=True, editable=False)
    state = models.CharField(_("state"), max_length=10, default="valid",
                             choices=[("valid", _("Valid")), ("used", _("Checked in")), ("void", _("Void"))])
    checked_in_at = models.DateTimeField(_("checked in at"), null=True, blank=True, editable=False)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")


class EventVendor(SectorModel):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="vendors")
    vendor = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    service = models.CharField(_("service"), max_length=120, help_text="Sono, sécurité, décoration…")
    cost = money(_("cost"))
    confirmed = models.BooleanField(_("confirmed"), default=False)


class RentalItem(SectorModel):
    name = models.CharField(_("name"), max_length=100)
    quantity_owned = models.PositiveIntegerField(_("quantity owned"))
    price_per_day = money(_("price per day"))


class Rental(SectorModel):
    item = models.ForeignKey(RentalItem, on_delete=models.PROTECT, related_name="rentals")
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    event = models.ForeignKey(Event, null=True, blank=True, on_delete=models.SET_NULL, related_name="rentals")
    quantity = models.PositiveIntegerField(_("quantity"))
    start_date = models.DateField(_("from"))
    end_date = models.DateField(_("to"))
    state = models.CharField(_("state"), max_length=10, default="booked",
                             choices=[("booked", _("Booked")), ("out", _("Out")), ("returned", _("Returned")),
                                      ("cancelled", _("Cancelled"))])
