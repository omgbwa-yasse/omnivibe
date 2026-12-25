from decimal import Decimal

from django.conf import settings
from django.db import models

from omni.core.models import Entity


class Claim(models.Model):
    """Claim form sent to one insurer: draft → submitted → settled."""

    class State(models.TextChoices):
        DRAFT = "draft", "Brouillon"
        SUBMITTED = "submitted", "Envoyé"
        SETTLED = "settled", "Réglé"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    insurer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    number = models.CharField(max_length=40)
    until = models.DateField()
    state = models.CharField(max_length=10, choices=State.choices, default=State.DRAFT)
    total = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal(0))
    accepted = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal(0))
    submitted_on = models.DateField(null=True, blank=True)
    settled_on = models.DateField(null=True, blank=True)
    reference = models.CharField(max_length=60, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], name="hib_claim_number")]

    def __str__(self) -> str:
        return self.number


class ClaimLine(models.Model):
    claim = models.ForeignKey(Claim, on_delete=models.CASCADE, related_name="lines")
    invoice = models.OneToOneField("omni_sales.SalesDocument", on_delete=models.PROTECT, related_name="+")
    label = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=16, decimal_places=2)
    accepted = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    reason = models.CharField(max_length=255, blank=True)

    def __str__(self) -> str:
        return f"{self.claim_id}: {self.label}"
