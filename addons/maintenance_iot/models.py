"""Connected sensors that send meter readings, with alert thresholds."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Sensor(SectorModel):
    name = models.CharField(_("name"), max_length=150)
    meter = models.ForeignKey("omni_maintenance.Meter", on_delete=models.CASCADE, related_name="+",
                              verbose_name=_("meter"))
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
                              verbose_name=_("readings recorded in the name of"))
    token_hash = models.CharField(max_length=64, editable=False, db_index=True)
    token_hint = models.CharField(_("token (end)"), max_length=8, blank=True, editable=False)
    alert_above = models.DecimalField(_("alert above"), max_digits=14, decimal_places=3, null=True, blank=True)
    alert_below = models.DecimalField(_("alert below"), max_digits=14, decimal_places=3, null=True, blank=True)
    open_request = models.BooleanField(_("open a maintenance request on alert"), default=True)
    last_seen = models.DateTimeField(_("last reading"), null=True, blank=True, editable=False)
    last_value = models.DecimalField(_("last value"), max_digits=14, decimal_places=3, null=True, blank=True,
                                     editable=False)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["name"]


class Alert(SectorModel):
    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name="alerts")
    value = models.DecimalField(_("value"), max_digits=14, decimal_places=3)
    kind = models.CharField(_("kind"), max_length=6, choices=[("above", _("Above")), ("below", _("Below"))])
    request_number = models.CharField(_("maintenance request"), max_length=40, blank=True)

    class Meta:
        ordering = ["-id"]
