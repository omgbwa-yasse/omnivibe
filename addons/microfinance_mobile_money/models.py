"""One mobile money request per payment: the amount asked for a loan, then the repayment it became."""
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class RepaymentRequest(models.Model):
    class State(models.TextChoices):
        REQUESTED = "requested", _("Lien envoyé")
        REPAID = "repaid", _("Remboursé")
        FAILED = "failed", _("À régulariser")
        CANCELLED = "cancelled", _("Annulé")

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    loan = models.ForeignKey("omni_microfinance.Loan", on_delete=models.PROTECT, related_name="+")
    payment = models.OneToOneField("omni_payments.Payment", on_delete=models.PROTECT, related_name="+")
    amount = models.DecimalField(max_digits=20, decimal_places=4)
    due_date = models.DateField(null=True, blank=True)
    link = models.CharField(max_length=255, blank=True)
    sms_state = models.CharField(max_length=10, blank=True)
    state = models.CharField(max_length=10, choices=State.choices, default=State.REQUESTED)
    repayment = models.ForeignKey("omni_microfinance.Repayment", null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="+")
    error = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.loan_id} {self.amount} {self.state}"
