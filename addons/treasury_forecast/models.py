"""13-week cash forecast with scenarios."""
from __future__ import annotations

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Forecast(SectorModel):
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        DONE = "done", _("Computed")

    name = models.CharField(_("name"), max_length=120)
    start = models.DateField(_("week of"))
    weeks = models.PositiveSmallIntegerField(_("weeks"), default=13, validators=[MinValueValidator(1),
                                                                                MaxValueValidator(52)])
    collection_rate = models.DecimalField(_("customers who pay (%)"), max_digits=5, decimal_places=2, default=100,
                                          validators=[MinValueValidator(0), MaxValueValidator(100)])
    collection_delay = models.PositiveSmallIntegerField(_("customer delay (days)"), default=0)
    payment_delay = models.PositiveSmallIntegerField(_("delay of our payments (days)"), default=0)
    opening = models.DecimalField(_("opening cash"), max_digits=20, decimal_places=2, default=0, editable=False)
    rows = models.JSONField(_("weeks"), default=list, blank=True, editable=False)
    lowest = models.DecimalField(_("lowest balance"), max_digits=20, decimal_places=2, default=0, editable=False)
    state = models.CharField(_("state"), max_length=8, choices=State.choices, default=State.DRAFT)

    class Meta:
        ordering = ["-start", "name"]
