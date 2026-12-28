"""Chemicals register: safety data sheets, hazard pictograms, storage zone, exposure of employees."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, qty


class Chemical(SectorModel):
    class State(models.TextChoices):
        ACTIVE = "active", _("In use")
        WITHDRAWN = "withdrawn", _("Withdrawn")

    name = models.CharField(_("name"), max_length=200)
    cas_number = models.CharField(_("CAS number"), max_length=20, blank=True)
    supplier = models.CharField(_("supplier"), max_length=150, blank=True)
    pictograms = models.CharField(_("GHS pictograms"), max_length=100, blank=True,
                                  help_text="GHS01..GHS09, separated by commas")
    cmr = models.BooleanField(_("carcinogenic, mutagenic or reprotoxic"), default=False)
    sds_date = models.DateField(_("safety data sheet date"), null=True, blank=True)
    zone = models.ForeignKey("omni_ohs.Zone", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    quantity = qty(_("stored quantity"))
    unit = models.CharField(_("unit"), max_length=10, default="L")
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.ACTIVE)

    class Meta:
        ordering = ["name"]


class Exposure(SectorModel):
    chemical = models.ForeignKey(Chemical, on_delete=models.CASCADE, related_name="exposures")
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.PROTECT, related_name="+")
    started_on = models.DateField(_("since"))
    ended_on = models.DateField(_("until"), null=True, blank=True)
    hours_per_week = qty(_("hours per week"))
    protection = models.CharField(_("protection worn"), max_length=200, blank=True)

    class Meta:
        ordering = ["-started_on"]
