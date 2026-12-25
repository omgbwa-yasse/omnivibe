"""Module 11 Rendez-vous: bookable services, providers (people or rooms), weekly availability, bookings."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class BookableService(SectorModel):
    name = models.CharField(_("name"), max_length=120)
    duration_minutes = models.PositiveIntegerField(_("duration (min)"), default=30)
    price = money(_("price"))
    product = models.ForeignKey("omni_products.Product", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")
    is_active = models.BooleanField(_("active"), default=True)


class Provider(SectorModel):
    name = models.CharField(_("name"), max_length=120)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                             related_name="+")
    services = models.ManyToManyField(BookableService, blank=True, related_name="providers")
    is_active = models.BooleanField(_("active"), default=True)


class Availability(SectorModel):
    provider = models.ForeignKey(Provider, on_delete=models.CASCADE, related_name="availabilities")
    weekday = models.PositiveSmallIntegerField(_("weekday (0=Monday)"))
    start = models.TimeField(_("from"))
    end = models.TimeField(_("to"))


class Appointment(SectorModel):
    class State(models.TextChoices):
        BOOKED = "booked", _("Booked")
        CONFIRMED = "confirmed", _("Confirmed")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")
        NO_SHOW = "no_show", _("No show")

    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    service = models.ForeignKey(BookableService, on_delete=models.PROTECT, related_name="appointments")
    provider = models.ForeignKey(Provider, on_delete=models.PROTECT, related_name="appointments")
    start = models.DateTimeField(_("start"))
    end = models.DateTimeField(_("end"))
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.BOOKED)
    notes = models.TextField(_("notes"), blank=True)
    cancel_reason = models.CharField(_("cancellation reason"), max_length=255, blank=True)

    class Meta:
        ordering = ["start"]
        indexes = [models.Index(fields=["provider", "start"], name="appt_provider_start")]
