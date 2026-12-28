"""Disciplinary procedures: facts, convocation to a hearing, decision (sanction), closing."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Case(SectorModel):
    class State(models.TextChoices):
        OPEN = "open", _("Facts recorded")
        CONVENED = "convened", _("Hearing convened")
        DECIDED = "decided", _("Sanction decided")
        CLOSED = "closed", _("Closed")
        CANCELLED = "cancelled", _("Dropped")

    class Sanction(models.TextChoices):
        NONE = "none", _("No sanction")
        WARNING = "warning", _("Warning")
        BLAME = "blame", _("Blame")
        SUSPENSION = "suspension", _("Suspension without pay")
        DEMOTION = "demotion", _("Demotion")
        DISMISSAL = "dismissal", _("Dismissal")

    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.PROTECT, related_name="+")
    facts = models.TextField(_("facts"))
    fact_date = models.DateField(_("date of the facts"))
    known_on = models.DateField(_("facts known on"))
    hearing_at = models.DateTimeField(_("hearing"), null=True, blank=True, editable=False)
    convened_on = models.DateField(_("convened on"), null=True, blank=True, editable=False)
    employee_statement = models.TextField(_("employee's explanations"), blank=True)
    sanction = models.CharField(_("sanction"), max_length=12, choices=Sanction.choices, blank=True, editable=False)
    suspension_days = models.PositiveIntegerField(_("suspension days"), default=0, editable=False)
    decided_on = models.DateField(_("decided on"), null=True, blank=True, editable=False)
    reasons = models.TextField(_("reasons of the decision"), blank=True, editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.OPEN)

    class Meta:
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"{self.number or self.pk} — {self.employee}"
