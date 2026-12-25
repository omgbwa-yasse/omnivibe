from django.conf import settings
from django.db import models

from omni.core.models import Entity


class Filing(models.Model):
    """Filing and payment of one frozen declaration (DIPE…)."""

    class State(models.TextChoices):
        TO_FILE = "to_file", "À déposer"
        FILED = "filed", "Déposée"
        PAID = "paid", "Payée"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    declaration = models.OneToOneField("omni_payroll.Declaration", on_delete=models.CASCADE, related_name="filing")
    state = models.CharField(max_length=10, choices=State.choices, default=State.TO_FILE)
    amount_due = models.DecimalField(max_digits=16, decimal_places=2, default=0)
    reference = models.CharField(max_length=60, blank=True)
    filed_on = models.DateField(null=True, blank=True)
    filed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    paid_amount = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    paid_on = models.DateField(null=True, blank=True)
    receipt = models.CharField(max_length=60, blank=True)
    paid_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.declaration_id} ({self.state})"
