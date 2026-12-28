"""GPS trackers of the rental vehicles: positions and alerts."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Tracker(SectorModel):
    vehicle = models.OneToOneField("omni_vehicle_rental.FleetVehicle", on_delete=models.CASCADE, related_name="+",
                                   verbose_name=_("vehicle"))
    label = models.CharField(_("device"), max_length=80, blank=True, help_text="modèle ou numéro IMEI")
    token_hash = models.CharField(max_length=64, editable=False, db_index=True)
    token_hint = models.CharField(_("token (end)"), max_length=8, blank=True, editable=False)
    is_active = models.BooleanField(_("active"), default=True)
    last_at = models.DateTimeField(_("last position at"), null=True, blank=True, editable=False)
    last_lat = models.DecimalField(_("latitude"), max_digits=9, decimal_places=6, null=True, blank=True, editable=False)
    last_lon = models.DecimalField(_("longitude"), max_digits=9, decimal_places=6, null=True, blank=True, editable=False)
    last_speed = models.DecimalField(_("speed (km/h)"), max_digits=5, decimal_places=1, null=True, blank=True,
                                     editable=False)

    class Meta:
        ordering = ["vehicle"]


class Position(SectorModel):
    tracker = models.ForeignKey(Tracker, on_delete=models.CASCADE, related_name="positions")
    at = models.DateTimeField(_("at"))
    lat = models.DecimalField(_("latitude"), max_digits=9, decimal_places=6)
    lon = models.DecimalField(_("longitude"), max_digits=9, decimal_places=6)
    speed = models.DecimalField(_("speed (km/h)"), max_digits=5, decimal_places=1, null=True, blank=True)

    class Meta:
        ordering = ["-at"]
        indexes = [models.Index(fields=["tracker", "at"])]


class Alert(SectorModel):
    class Kind(models.TextChoices):
        SPEED = "speed", _("Over-speed")
        ZONE = "zone", _("Out of the allowed zone")
        UNRENTED = "unrented", _("Moving without a rental agreement")

    tracker = models.ForeignKey(Tracker, on_delete=models.CASCADE, related_name="alerts")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices)
    at = models.DateTimeField(_("at"))
    detail = models.CharField(_("detail"), max_length=300)
    agreement_number = models.CharField(_("agreement"), max_length=40, blank=True)
    handled = models.BooleanField(_("handled"), default=False)

    class Meta:
        ordering = ["-at"]
