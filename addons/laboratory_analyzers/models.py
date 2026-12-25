"""An analyser of the laboratory, and the messages it sent."""
from __future__ import annotations

import secrets

from django.conf import settings
from django.db import models


def new_token() -> str:
    return secrets.token_urlsafe(24)


class Analyzer(models.Model):
    PROTOCOLS = [("hl7", "HL7 v2 (ORU^R01)"), ("astm", "ASTM E1394 / LIS2-A2")]

    entity_id = models.IntegerField(db_index=True)
    name = models.CharField(max_length=120)                       # « Mindray BC-5150 (hématologie) »
    protocol = models.CharField(max_length=4, choices=PROTOCOLS, default="hl7")
    code_map = models.JSONField(default=dict, blank=True)         # analyser code -> catalogue code
    token = models.CharField(max_length=64, default=new_token, unique=True)
    active = models.BooleanField(default=True)
    last_seen = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class AnalyzerMessage(models.Model):
    STATUSES = [("ok", "Traité"), ("partial", "Traité en partie"), ("error", "Refusé")]

    analyzer = models.ForeignKey(Analyzer, on_delete=models.CASCADE, related_name="messages")
    entity_id = models.IntegerField(db_index=True)
    channel = models.CharField(max_length=8, default="http")      # http | mllp | screen | demo
    raw = models.TextField()
    status = models.CharField(max_length=8, choices=STATUSES, default="ok")
    samples = models.JSONField(default=list)                      # sample numbers seen
    filled = models.PositiveIntegerField(default=0)
    problems = models.JSONField(default=list)                     # ["Échantillon X inconnu", …]
    received_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-received_at"]

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"
