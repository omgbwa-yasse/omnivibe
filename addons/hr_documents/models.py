"""HR certificates: requested by HR or by the employee, issued with a number and a frozen text."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Certificate(SectorModel):
    class Kind(models.TextChoices):
        EMPLOYMENT = "employment", _("Employment attestation")
        WORK = "work", _("Work certificate (after leaving)")
        SALARY = "salary", _("Salary certificate")

    class State(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        ISSUED = "issued", _("Issued")
        REFUSED = "refused", _("Refused")

    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.PROTECT, related_name="+")
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices)
    purpose = models.CharField(_("purpose"), max_length=200, blank=True, help_text=_("e.g. bank, embassy"))
    months = models.PositiveIntegerField(_("months of salary shown"), default=3)
    body = models.TextField(_("text"), blank=True, editable=False)
    issued_on = models.DateField(_("issued on"), null=True, blank=True, editable=False)
    signatory = models.CharField(_("signatory"), max_length=150, blank=True)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.REQUESTED)

    class Meta:
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"{self.number or self.get_kind_display()} — {self.employee}"
