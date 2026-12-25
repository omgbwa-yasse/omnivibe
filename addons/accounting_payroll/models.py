from django.db import models

from omni.core.models import Entity


class Posting(models.Model):
    """Accounting state of one closed pay period."""

    class State(models.TextChoices):
        POSTED = "posted", "Passée"
        BLOCKED = "blocked", "Bloquée"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    period = models.OneToOneField("omni_payroll.PayPeriod", on_delete=models.CASCADE, related_name="posting")
    state = models.CharField(max_length=10, choices=State.choices)
    entry_id = models.CharField(max_length=40, blank=True)
    entry_number = models.CharField(max_length=40, blank=True)
    amount = models.DecimalField(max_digits=16, decimal_places=2, default=0)
    error = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.period_id} ({self.state})"
