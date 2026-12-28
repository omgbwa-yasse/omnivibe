"""Certified e-invoicing of the subscription invoices (module cloud_billing)."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Submission(SectorModel):
    class State(models.TextChoices):
        PENDING = "pending", _("To send")
        ACCEPTED = "accepted", _("Accepted")
        REJECTED = "rejected", _("Rejected")

    invoice = models.OneToOneField("omni_cloud_billing.Invoice", on_delete=models.PROTECT, related_name="+",
                                   verbose_name=_("subscription invoice"))
    payload = models.JSONField(_("data sent"), default=dict, editable=False)
    attempts = models.PositiveSmallIntegerField(_("attempts"), default=0, editable=False)
    tax_uid = models.CharField(_("tax administration id"), max_length=80, blank=True, editable=False)
    qr = models.CharField(_("QR code content"), max_length=500, blank=True, editable=False)
    error = models.CharField(_("reason of rejection"), max_length=500, blank=True, editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.PENDING)

    class Meta:
        ordering = ["-id"]
