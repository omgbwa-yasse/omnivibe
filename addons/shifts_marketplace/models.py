"""Shift marketplace: an employee offers his shift, a colleague takes it, the planner approves."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Offer(SectorModel):
    class State(models.TextChoices):
        OPEN = "open", _("Offered")
        CLAIMED = "claimed", _("Taken, to approve")
        APPROVED = "approved", _("Approved")
        REFUSED = "refused", _("Refused")
        WITHDRAWN = "withdrawn", _("Withdrawn")

    shift = models.ForeignKey("omni_shifts.Shift", on_delete=models.CASCADE, related_name="+")
    offered_by = models.ForeignKey("omni_hr.Employee", on_delete=models.PROTECT, related_name="+", editable=False)
    claimant = models.ForeignKey("omni_hr.Employee", null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="+", editable=False)
    note = models.CharField(_("note"), max_length=300, blank=True)
    decision_note = models.CharField(_("decision note"), max_length=300, blank=True, editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.OPEN)

    class Meta:
        ordering = ["-id"]
