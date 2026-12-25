"""A declaration sent to the customs system, and where it stands there."""
from __future__ import annotations

from django.conf import settings
from django.db import models


class CustomsSubmission(models.Model):
    STATUSES = [("sent", "Envoyée"), ("registered", "Enregistrée"), ("assessed", "Liquidée"),
                ("released", "Bon à enlever"), ("rejected", "Rejetée"), ("error", "En erreur")]

    declaration = models.OneToOneField("omni_freight_forwarding.Declaration", on_delete=models.CASCADE,
                                       related_name="+")
    entity_id = models.IntegerField(db_index=True)
    provider = models.CharField(max_length=10)
    ref = models.CharField(max_length=60, blank=True)               # registration number at customs
    status = models.CharField(max_length=10, choices=STATUSES, default="sent", db_index=True)
    message = models.TextField()                                    # XML sent
    customs_total = models.DecimalField(max_digits=16, decimal_places=2, null=True)
    release_number = models.CharField(max_length=60, blank=True)    # bon à enlever
    reason = models.CharField(max_length=300, blank=True)
    history = models.JSONField(default=list)                        # [{at, status, note}]
    sent_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    sent_at = models.DateTimeField(auto_now_add=True)
    checked_at = models.DateTimeField(null=True, blank=True)
    demo_step = models.PositiveSmallIntegerField(default=0)

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"
