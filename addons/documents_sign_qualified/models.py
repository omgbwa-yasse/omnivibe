"""Timestamps of the proofs, and envelopes sent to a qualified signature provider."""
from __future__ import annotations

from django.conf import settings
from django.db import models


class Timestamp(models.Model):
    request_id = models.UUIDField(db_index=True, null=True)      # documents_sign.SignatureRequest, if any
    entity_id = models.IntegerField(db_index=True)
    provider = models.CharField(max_length=20)
    sha256 = models.CharField(max_length=64)                     # what was timestamped
    gen_time = models.DateTimeField()
    serial = models.CharField(max_length=80)
    tsa = models.CharField(max_length=300, blank=True)           # TSA certificate subject, when given
    token = models.BinaryField()                                 # DER TimeStampResp, as received
    demo = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"


class QualifiedEnvelope(models.Model):
    STATUSES = [("sent", "Chez le prestataire"), ("signed", "Signé (qualifié)"), ("declined", "Refusé"),
                ("expired", "Expiré"), ("error", "En erreur")]

    request_id = models.UUIDField(unique=True)
    entity_id = models.IntegerField(db_index=True)
    provider = models.CharField(max_length=20)
    ref = models.CharField(max_length=120)
    status = models.CharField(max_length=10, choices=STATUSES, default="sent")
    message = models.CharField(max_length=300, blank=True)
    signed_pdf = models.FileField(upload_to="signatures/qualified/%Y/%m", blank=True)
    sent_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    sent_at = models.DateTimeField(auto_now_add=True)
    checked_at = models.DateTimeField(null=True, blank=True)
    signed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"
