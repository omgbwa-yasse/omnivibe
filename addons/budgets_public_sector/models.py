"""Public expenditure chain on a budget commitment: visa, commitment, liquidation, order, payment."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money

USER = settings.AUTH_USER_MODEL


class Expenditure(SectorModel):
    class Stage(models.TextChoices):
        PROPOSED = "proposed", _("Proposed")
        VISA = "visa", _("Endorsed by financial control")
        LIQUIDATED = "liquidated", _("Liquidated (service done)")
        ORDERED = "ordered", _("Payment ordered")
        PAID = "paid", _("Paid by the public accountant")
        REJECTED = "rejected", _("Rejected")

    number = models.CharField(_("number"), max_length=30, blank=True, editable=False)
    commitment = models.OneToOneField("omni_budgets.Commitment", on_delete=models.PROTECT, related_name="+",
                                      verbose_name=_("commitment"))
    service_done_on = models.DateField(_("service done on"), null=True, blank=True)
    liquidated = money(_("amount liquidated"), editable=False)
    order_number = models.CharField(_("payment order"), max_length=30, blank=True, editable=False)
    paid = money(_("amount paid"), editable=False)
    visa_by = models.ForeignKey(USER, null=True, on_delete=models.PROTECT, related_name="+", editable=False)
    liquidated_by = models.ForeignKey(USER, null=True, on_delete=models.PROTECT, related_name="+", editable=False)
    ordered_by = models.ForeignKey(USER, null=True, on_delete=models.PROTECT, related_name="+", editable=False)
    paid_by = models.ForeignKey(USER, null=True, on_delete=models.PROTECT, related_name="+", editable=False)
    rejection = models.CharField(_("reason of rejection"), max_length=300, blank=True, editable=False)
    stage = models.CharField(_("stage"), max_length=10, choices=Stage.choices, default=Stage.PROPOSED)

    class Meta:
        ordering = ["-id"]
