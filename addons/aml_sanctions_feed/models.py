"""One update of one sanctions list for one entity."""
from __future__ import annotations

from django.db import models


class ListUpdate(models.Model):
    entity_id = models.IntegerField(db_index=True)
    code = models.CharField(max_length=10)                 # un, eu, ofac
    provider = models.CharField(max_length=10)
    status = models.CharField(max_length=5, choices=[("ok", "Réussie"), ("error", "En erreur")])
    entries = models.PositiveIntegerField(default=0)
    added = models.PositiveIntegerField(default=0)
    removed = models.PositiveIntegerField(default=0)
    published = models.CharField(max_length=40, blank=True)  # date given by the publisher, if any
    error = models.CharField(max_length=300, blank=True)
    at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-at", "-pk"]

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"
