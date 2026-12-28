"""Zones where a mobile punch is allowed, and the trace of every geolocated attempt."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Zone(SectorModel):
    name = models.CharField(_("name"), max_length=120)
    latitude = models.DecimalField(_("latitude"), max_digits=9, decimal_places=6)
    longitude = models.DecimalField(_("longitude"), max_digits=9, decimal_places=6)
    radius_m = models.PositiveIntegerField(_("radius (m)"), default=150)
    unit = models.ForeignKey("omni_core.Unit", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                             help_text=_("Empty: every unit of the entity"))
    is_active = models.BooleanField(_("active"), default=True)

    def __str__(self) -> str:
        return self.name


class Attempt(SectorModel):
    class Result(models.TextChoices):
        ACCEPTED = "accepted", _("Accepted")
        OUTSIDE = "outside", _("Outside every zone")
        IMPRECISE = "imprecise", _("Position too imprecise")

    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="+")
    at = models.DateTimeField(_("time"), auto_now_add=True)
    latitude = models.DecimalField(_("latitude"), max_digits=9, decimal_places=6)
    longitude = models.DecimalField(_("longitude"), max_digits=9, decimal_places=6)
    accuracy_m = models.PositiveIntegerField(_("accuracy (m)"), default=0)
    zone = models.ForeignKey(Zone, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    distance_m = models.PositiveIntegerField(_("distance to the zone (m)"), default=0)
    result = models.CharField(_("result"), max_length=10, choices=Result.choices)
    punch = models.ForeignKey("omni_attendance.Punch", null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="+")

    class Meta:
        ordering = ["-at"]
