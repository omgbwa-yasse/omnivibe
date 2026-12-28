"""Rental reservations made online by customers (portal)."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class OnlineReservation(SectorModel):
    reservation = models.OneToOneField("omni_vehicle_rental.Reservation", on_delete=models.CASCADE, related_name="+",
                                       verbose_name=_("reservation"))
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.CASCADE, related_name="+",
                                verbose_name=_("customer"))
    quote = models.JSONField(_("price shown"), default=dict, editable=False)

    class Meta:
        ordering = ["-id"]
