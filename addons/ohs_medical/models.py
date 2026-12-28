"""Occupational medicine: hiring, periodic, return-to-work and on-request visits, with the fitness outcome."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Visit(SectorModel):
    class Kind(models.TextChoices):
        HIRING = "hiring", _("Hiring visit")
        PERIODIC = "periodic", _("Periodic visit")
        RETURN = "return", _("Return to work")
        REQUEST = "request", _("On request")

    class Outcome(models.TextChoices):
        NONE = "", _("Not seen yet")
        FIT = "fit", _("Fit")
        RESTRICTED = "restricted", _("Fit with restrictions")
        TEMP_UNFIT = "temp_unfit", _("Temporarily unfit")
        UNFIT = "unfit", _("Unfit")

    class State(models.TextChoices):
        PLANNED = "planned", _("Planned")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")

    number = models.CharField(_("number"), max_length=30, blank=True, editable=False)
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.PROTECT, related_name="+")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.PERIODIC)
    due_on = models.DateField(_("due on"))
    done_on = models.DateField(_("done on"), null=True, blank=True, editable=False)
    doctor = models.CharField(_("doctor"), max_length=150, blank=True)
    outcome = models.CharField(_("fitness"), max_length=12, choices=Outcome.choices, blank=True, default="",
                               editable=False)
    restrictions = models.TextField(_("restrictions"), blank=True, editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.PLANNED)

    class Meta:
        ordering = ["due_on"]
