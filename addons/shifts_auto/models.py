"""A run of the automatic planner on a draft roster: what it filled and what stayed open."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Run(SectorModel):
    class State(models.TextChoices):
        READY = "ready", _("To run")
        DONE = "done", _("Done")

    roster = models.ForeignKey("omni_shifts.Roster", on_delete=models.CASCADE, related_name="+")
    filled = models.PositiveIntegerField(_("shifts created"), default=0, editable=False)
    unfilled = models.PositiveIntegerField(_("places left open"), default=0, editable=False)
    details = models.JSONField(_("open places"), default=list, blank=True, editable=False)
    state = models.CharField(_("state"), max_length=8, choices=State.choices, default=State.READY)

    class Meta:
        ordering = ["-id"]
