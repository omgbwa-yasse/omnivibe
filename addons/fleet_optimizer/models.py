"""Coordinates of delivery points and depots, to put the deliveries of a round in the shortest order."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Depot(SectorModel):
    name = models.CharField(_("name"), max_length=150)
    latitude = models.DecimalField(_("latitude"), max_digits=9, decimal_places=6)
    longitude = models.DecimalField(_("longitude"), max_digits=9, decimal_places=6)
    is_default = models.BooleanField(_("default depot"), default=False)

    class Meta:
        ordering = ["-is_default", "name"]


class Point(SectorModel):
    delivery = models.OneToOneField("omni_fleet.Delivery", on_delete=models.CASCADE, related_name="+",
                                    verbose_name=_("delivery"))
    latitude = models.DecimalField(_("latitude"), max_digits=9, decimal_places=6)
    longitude = models.DecimalField(_("longitude"), max_digits=9, decimal_places=6)

    class Meta:
        ordering = ["id"]


class Plan(SectorModel):
    round = models.ForeignKey("omni_fleet.Round", on_delete=models.CASCADE, related_name="+",
                              verbose_name=_("round"))
    depot = models.ForeignKey(Depot, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    return_to_depot = models.BooleanField(_("back to the depot"), default=True)
    km_before = models.DecimalField(_("distance before (km)"), max_digits=9, decimal_places=1, default=0,
                                    editable=False)
    km_after = models.DecimalField(_("distance after (km)"), max_digits=9, decimal_places=1, default=0,
                                   editable=False)
    unplaced = models.JSONField(_("deliveries without coordinates"), default=list, blank=True, editable=False)
    applied = models.BooleanField(_("order applied"), default=False, editable=False)

    class Meta:
        ordering = ["-id"]
