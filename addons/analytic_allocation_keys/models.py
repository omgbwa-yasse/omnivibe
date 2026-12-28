"""Allocation keys: a quantity per section (headcount, area, manual), turned into percentages."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, qty


class Key(SectorModel):
    class Basis(models.TextChoices):
        MANUAL = "manual", _("Quantities entered")
        HEADCOUNT = "headcount", _("Headcount of the unit of each section")

    name = models.CharField(_("name"), max_length=150)
    axis = models.ForeignKey("omni_analytic.Axis", on_delete=models.PROTECT, related_name="+")
    basis = models.CharField(_("basis"), max_length=10, choices=Basis.choices, default=Basis.MANUAL)
    unit_label = models.CharField(_("unit"), max_length=30, default="m²")
    rule = models.ForeignKey("omni_analytic.DistributionRule", null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="+", verbose_name=_("distribution rule fed"))
    percentages = models.JSONField(_("percentages"), default=list, blank=True, editable=False)

    class Meta:
        ordering = ["name"]


class KeyValue(SectorModel):
    key = models.ForeignKey(Key, on_delete=models.CASCADE, related_name="values")
    section = models.ForeignKey("omni_analytic.Section", on_delete=models.PROTECT, related_name="+")
    quantity = qty(_("quantity"))

    class Meta:
        ordering = ["section"]
        constraints = [models.UniqueConstraint(fields=["key", "section"], name="akey_value_uniq")]
