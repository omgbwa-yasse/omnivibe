"""Barcode / RFID reading on the physical inventory of module fixed_assets (its Inventory and Count)."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Scan(SectorModel):
    class Condition(models.TextChoices):
        GOOD = "good", _("Good")
        DAMAGED = "damaged", _("Damaged")

    inventory = models.ForeignKey("omni_fixed_assets.Inventory", on_delete=models.CASCADE, related_name="+",
                                  verbose_name=_("inventory"))
    code = models.CharField(_("code read"), max_length=80)
    location = models.CharField(_("where it was found"), max_length=200, blank=True)
    condition = models.CharField(_("condition"), max_length=8, choices=Condition.choices, default=Condition.GOOD)
    asset = models.ForeignKey("omni_fixed_assets.Asset", null=True, blank=True, on_delete=models.PROTECT,
                              related_name="+", editable=False)
    result = models.CharField(_("result"), max_length=12, blank=True, editable=False,
                              choices=[("counted", _("Counted")), ("unknown", _("Unknown code")),
                                       ("not_expected", _("Asset not in this inventory"))])
    scanned_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+",
                                   editable=False)

    class Meta:
        ordering = ["-id"]
