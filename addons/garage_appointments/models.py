"""Workshop appointments booked online by the customer on the portal."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class OnlineBooking(SectorModel):
    booking = models.OneToOneField("omni_garage.Booking", on_delete=models.CASCADE, related_name="+",
                                   verbose_name=_("appointment"))
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.CASCADE, related_name="+",
                                verbose_name=_("customer"))
    reminded_at = models.DateTimeField(_("reminder sent"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["-id"]
