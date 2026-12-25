"""Add-on payments_mobile_money — one payment request sent to a mobile money operator."""
from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models


class MobileMoneyRequest(models.Model):
    class Status(models.TextChoices):
        WAITING = "waiting", "Lien envoyé"            # the customer has not given a number yet
        SENT = "sent", "À valider sur le téléphone"
        SUCCESSFUL = "successful", "Payé"
        FAILED = "failed", "Refusé"
        EXPIRED = "expired", "Expiré"

    entity = models.ForeignKey("omni_core.Entity", on_delete=models.CASCADE, related_name="+")
    payment = models.ForeignKey("omni_payments.Payment", on_delete=models.PROTECT, related_name="mobile_money")
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    provider = models.CharField(max_length=20)
    operator = models.CharField(max_length=20, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.WAITING)
    provider_ref = models.CharField(max_length=100, blank=True)
    message = models.CharField(max_length=300, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    expires_at = models.DateTimeField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "expires_at"])]

    def __str__(self):
        return f"{self.payment_id} {self.get_status_display()}"
