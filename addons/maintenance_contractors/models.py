"""Maintenance contractors: contract, accreditations, response time, quote and rating per work order."""
from __future__ import annotations

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class Contractor(SectorModel):
    name = models.CharField(_("name"), max_length=200)
    trades = models.CharField(_("trades"), max_length=200, help_text="électricité, froid, ascenseurs…")
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    email = models.EmailField(_("email"), blank=True)
    accreditation = models.CharField(_("accreditation"), max_length=150, blank=True)
    accreditation_until = models.DateField(_("accreditation valid until"), null=True, blank=True)
    response_hours = models.PositiveSmallIntegerField(_("contractual response time (hours)"), default=24)
    hourly_rate = money(_("hourly rate"))
    contract_until = models.DateField(_("contract until"), null=True, blank=True)
    rating = models.DecimalField(_("average rating"), max_digits=3, decimal_places=2, null=True, blank=True,
                                 editable=False)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["name"]


class Assignment(SectorModel):
    class State(models.TextChoices):
        ASKED = "asked", _("Quote asked")
        QUOTED = "quoted", _("Quoted")
        ORDERED = "ordered", _("Ordered")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")

    work_order = models.ForeignKey("omni_maintenance.WorkOrder", on_delete=models.CASCADE, related_name="+",
                                   verbose_name=_("work order"))
    contractor = models.ForeignKey(Contractor, on_delete=models.PROTECT, related_name="assignments")
    quote = money(_("quote"), editable=False)
    invoiced = money(_("invoiced"), editable=False)
    ordered_at = models.DateTimeField(_("ordered at"), null=True, blank=True, editable=False)
    arrived_at = models.DateTimeField(_("on site at"), null=True, blank=True, editable=False)
    late = models.BooleanField(_("response time missed"), default=False, editable=False)
    score = models.PositiveSmallIntegerField(_("rating (1-5)"), null=True, blank=True, editable=False,
                                             validators=[MinValueValidator(1), MaxValueValidator(5)])
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.ASKED)

    class Meta:
        ordering = ["-id"]
