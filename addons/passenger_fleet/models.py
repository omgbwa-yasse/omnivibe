"""Link between the buses of passenger transport and the vehicles of the fleet."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Link(SectorModel):
    bus = models.OneToOneField("omni_passenger_transport.Bus", on_delete=models.CASCADE, related_name="+",
                               verbose_name=_("bus"))
    vehicle = models.OneToOneField("omni_fleet.Vehicle", on_delete=models.PROTECT, related_name="+",
                                   verbose_name=_("fleet vehicle"))

    class Meta:
        ordering = ["bus"]
