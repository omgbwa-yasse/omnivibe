"""The journal of the calls made to (or received from) outside services."""
from __future__ import annotations

from django.db import models


class ConnectorCall(models.Model):
    DIRECTIONS = [("out", "Sortant"), ("in", "Entrant")]
    STATUSES = [("ok", "Réussi"), ("error", "En erreur")]

    connector = models.CharField(max_length=60, db_index=True)
    provider = models.CharField(max_length=40)
    entity_id = models.IntegerField(null=True, db_index=True)
    direction = models.CharField(max_length=3, choices=DIRECTIONS, default="out")
    operation = models.CharField(max_length=80)
    status = models.CharField(max_length=5, choices=STATUSES)
    duration_ms = models.PositiveIntegerField(default=0)
    detail = models.CharField(max_length=300, blank=True)
    error = models.CharField(max_length=500, blank=True)
    at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-at", "-pk"]

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"
