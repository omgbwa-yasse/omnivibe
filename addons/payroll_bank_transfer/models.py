"""Transfer batches of a closed pay period: one for the banks, one for Mobile Money, with their lines."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class TransferBatch(models.Model):
    CHANNELS = [("bank", _("Bank transfer")), ("mobile_money", _("Mobile money"))]
    STATES = [("draft", _("Draft")), ("exported", _("File produced")), ("executed", _("Executed"))]

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    period = models.ForeignKey("omni_payroll.PayPeriod", on_delete=models.PROTECT, related_name="+")
    channel = models.CharField(max_length=12, choices=CHANNELS)
    state = models.CharField(max_length=10, choices=STATES, default="draft")
    total = models.DecimalField(max_digits=16, decimal_places=2, default=0)
    count = models.PositiveIntegerField(default=0)
    reference = models.CharField(max_length=35, blank=True)
    exported_at = models.DateTimeField(null=True, blank=True)
    exported_format = models.CharField(max_length=8, blank=True)
    account = models.ForeignKey("omni_treasury.CashAccount", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")
    executed_on = models.DateField(null=True, blank=True)
    movement = models.ForeignKey("omni_treasury.CashMovement", null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="+")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["period", "channel"], name="pbt_batch_once")]

    def __str__(self) -> str:
        return f"{self.get_channel_display()} {self.reference}"


class TransferLine(models.Model):
    batch = models.ForeignKey(TransferBatch, null=True, blank=True, on_delete=models.CASCADE, related_name="lines")
    period = models.ForeignKey("omni_payroll.PayPeriod", on_delete=models.CASCADE, related_name="+")
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.PROTECT, related_name="+")
    payslip_number = models.CharField(max_length=40, blank=True)
    name = models.CharField(max_length=200)
    bank_name = models.CharField(max_length=100, blank=True)
    account = models.CharField(max_length=40, blank=True)          # IBAN / RIB, or mobile money number
    amount = models.DecimalField(max_digits=16, decimal_places=2)
    missing = models.BooleanField(default=False)                   # no payment details: paid another way

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} {self.amount}"
