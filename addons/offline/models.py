"""Journal of the operations sent by the field apps: one row per operation id drawn on the phone."""
from __future__ import annotations

from django.conf import settings
from django.db import models


class OfflineOperation(models.Model):
    STATUS = [("applied", "Appliquée"), ("refused", "Refusée")]

    client_id = models.CharField(max_length=64, unique=True)
    app = models.CharField(max_length=40)
    kind = models.CharField(max_length=40)
    entity_id = models.IntegerField()
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    device = models.CharField(max_length=80, blank=True)
    occurred_at = models.DateTimeField()
    received_at = models.DateTimeField(auto_now_add=True)
    data = models.JSONField(default=dict)
    status = models.CharField(max_length=10, choices=STATUS)
    result = models.JSONField(default=dict)
    error = models.TextField(blank=True)

    class Meta:
        ordering = ["-received_at"]
        indexes = [models.Index(fields=["app", "entity_id", "user"])]

    def __str__(self) -> str:
        return f"{self.app}:{self.kind}:{self.client_id}"
