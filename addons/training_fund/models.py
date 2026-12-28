"""Funding of training: request to a funder, agreement, payment received, what is left to pay."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class Funding(SectorModel):
    class Scheme(models.TextChoices):
        FNE = "fne", _("National employment fund")
        OPCO = "opco", _("Skills operator")
        DONOR = "donor", _("Donor or partner")
        OTHER = "other", _("Other")

    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SUBMITTED = "submitted", _("Submitted")
        APPROVED = "approved", _("Approved")
        PAID = "paid", _("Paid")
        REFUSED = "refused", _("Refused")

    number = models.CharField(_("number"), max_length=30, blank=True, editable=False)
    session = models.ForeignKey("omni_training.Session", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")
    funder = models.CharField(_("funder"), max_length=150)
    scheme = models.CharField(_("scheme"), max_length=8, choices=Scheme.choices, default=Scheme.FNE)
    total_cost = money(_("total cost"))
    requested = money(_("amount requested"))
    approved = money(_("amount approved"), editable=False)
    received = money(_("amount received"), editable=False)
    reference = models.CharField(_("funder reference"), max_length=60, blank=True)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.DRAFT)

    class Meta:
        ordering = ["-id"]

    @property
    def left_to_pay(self):
        return max(self.total_cost - self.received, 0)
