"""Insurance claims on repair orders: insurer, expert, agreement, deductible, split invoicing."""
from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Claim(SectorModel):
    class State(models.TextChoices):
        DECLARED = "declared", _("Declared")
        ASSESSED = "assessed", _("Assessed by the expert")
        AGREED = "agreed", _("Agreed by the insurer")
        REFUSED = "refused", _("Refused by the insurer")
        SETTLED = "settled", _("Invoiced")
        CANCELLED = "cancelled", _("Cancelled")

    number = models.CharField(_("number"), max_length=30, blank=True, editable=False)
    order = models.OneToOneField("omni_garage.RepairOrder", on_delete=models.PROTECT, related_name="+",
                                 verbose_name=_("repair order"))
    insurer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("insurer"))
    policy_number = models.CharField(_("policy number"), max_length=60)
    claim_reference = models.CharField(_("insurer's claim number"), max_length=60, blank=True)
    loss_date = models.DateField(_("date of the loss"))
    circumstances = models.TextField(_("circumstances"), blank=True)
    expert = models.CharField(_("expert"), max_length=200, blank=True)
    assessed_on = models.DateField(_("assessed on"), null=True, blank=True)
    assessed_amount = models.DecimalField(_("amount assessed"), max_digits=14, decimal_places=2, null=True, blank=True)
    agreed_amount = models.DecimalField(_("amount agreed by the insurer"), max_digits=14, decimal_places=2,
                                        null=True, blank=True)
    deductible = models.DecimalField(_("deductible (customer)"), max_digits=14, decimal_places=2, default=Decimal("0"))
    refusal_reason = models.CharField(_("reason for refusal"), max_length=300, blank=True, editable=False)
    insurer_invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.SET_NULL,
                                        related_name="+", editable=False, verbose_name=_("insurer invoice"))
    customer_credit = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.SET_NULL,
                                        related_name="+", editable=False, verbose_name=_("customer credit note"))
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.DECLARED, editable=False)

    class Meta:
        ordering = ["-id"]
