"""One card checkout opened at the provider for a payment link."""
from __future__ import annotations

from django.db import models


class CardCheckout(models.Model):
    STATUSES = [("pending", "En cours chez le prestataire"), ("paid", "Payé"), ("failed", "Refusé"),
                ("expired", "Abandonné")]

    request = models.ForeignKey("omni_payments_mobile_money.MobileMoneyRequest", on_delete=models.CASCADE,
                                related_name="card_checkouts")
    entity_id = models.IntegerField(db_index=True)
    provider = models.CharField(max_length=10)
    ref = models.CharField(max_length=120, db_index=True)
    status = models.CharField(max_length=8, choices=STATUSES, default="pending", db_index=True)
    redirect_url = models.URLField(max_length=1000, blank=True)
    message = models.CharField(max_length=300, blank=True)
    demo_answer = models.CharField(max_length=3, blank=True)        # demo: "ok" / "ko"
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"
