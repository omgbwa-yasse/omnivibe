from django.db import models

from modules.payroll.models import Payslip


class Sending(models.Model):
    payslip = models.ForeignKey(Payslip, on_delete=models.CASCADE, related_name="email_sendings")
    sent_to = models.EmailField(blank=True)
    sent_at = models.DateTimeField(auto_now_add=True)
    ok = models.BooleanField(default=False)
    error = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-sent_at"]

    def __str__(self) -> str:
        return f"{self.payslip_id} → {self.sent_to or '—'}"
