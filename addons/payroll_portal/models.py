"""Reads of the payslips by the employees (first read = acknowledgement of receipt)."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import EntityScopedModel


class PayslipRead(EntityScopedModel):
    payslip = models.OneToOneField("omni_payroll.Payslip", on_delete=models.CASCADE, related_name="+")
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="+")
    first_read_at = models.DateTimeField(_("first read"), auto_now_add=True)
    last_read_at = models.DateTimeField(_("last read"), auto_now=True)
    count = models.PositiveIntegerField(_("downloads"), default=0)

    class Meta:
        verbose_name = _("payslip read")
