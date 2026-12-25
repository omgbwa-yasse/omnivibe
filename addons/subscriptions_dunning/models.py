from django.db import models

from omni.core.models import Entity


class Step(models.Model):
    class Kind(models.TextChoices):
        REMINDER = "reminder", "Relance"
        SUSPENSION = "suspension", "Suspension"
        REACTIVATION = "reactivation", "Réactivation"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    subscription = models.ForeignKey("omni_subscriptions.Subscription", on_delete=models.CASCADE, related_name="+")
    invoice = models.ForeignKey("omni_sales.SalesDocument", on_delete=models.CASCADE, related_name="+")
    kind = models.CharField(max_length=12, choices=Kind.choices)
    level = models.PositiveSmallIntegerField(default=0)
    channel = models.CharField(max_length=10, blank=True)
    sent_to = models.CharField(max_length=200, blank=True)
    ok = models.BooleanField(default=True)
    error = models.CharField(max_length=255, blank=True)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-at"]
        constraints = [models.UniqueConstraint(fields=["invoice", "kind", "level"], name="dunning_step_once")]

    def __str__(self) -> str:
        return f"{self.subscription_id} {self.kind} {self.level}"
