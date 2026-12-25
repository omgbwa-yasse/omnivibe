"""A frozen PDF, its signers and the proof of each signature."""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models

from omni.core.models import Entity


class SignatureRequest(models.Model):
    STATUSES = [
        ("pending", "En attente de signatures"),
        ("signed", "Signé"),
        ("declined", "Refusé"),
        ("expired", "Expiré"),
        ("cancelled", "Annulé"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    title = models.CharField(max_length=200)
    message = models.CharField(max_length=500, blank=True)
    original = models.FileField(upload_to="signatures/%Y/%m")
    original_name = models.CharField(max_length=200)
    original_sha256 = models.CharField(max_length=64)
    status = models.CharField(max_length=10, choices=STATUSES, default="pending", db_index=True)
    source_type = models.CharField(max_length=80, blank=True)  # e.g. omni_contracts.contract
    source_id = models.CharField(max_length=64, blank=True)
    certificate = models.FileField(upload_to="signatures/%Y/%m", blank=True)
    proof = models.FileField(upload_to="signatures/%Y/%m", blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    expires_at = models.DateTimeField()
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title


class Signer(models.Model):
    STATUSES = [("pending", "À signer"), ("signed", "Signé"), ("declined", "Refusé")]

    request = models.ForeignKey(SignatureRequest, on_delete=models.CASCADE, related_name="signers")
    order = models.PositiveSmallIntegerField(default=1)
    name = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    status = models.CharField(max_length=10, choices=STATUSES, default="pending")
    code_hash = models.CharField(max_length=64, blank=True)
    code_expires_at = models.DateTimeField(null=True, blank=True)
    code_attempts = models.PositiveSmallIntegerField(default=0)
    viewed_at = models.DateTimeField(null=True, blank=True)
    signed_at = models.DateTimeField(null=True, blank=True)
    typed_name = models.CharField(max_length=200, blank=True)
    signature_png = models.TextField(blank=True)  # data URL of the drawn signature
    declined_reason = models.CharField(max_length=500, blank=True)
    ip = models.CharField(max_length=45, blank=True)
    user_agent = models.CharField(max_length=300, blank=True)
    evidence_sha256 = models.CharField(max_length=64, blank=True)  # chained with the previous signer's

    class Meta:
        ordering = ["order", "pk"]

    def __str__(self) -> str:
        return self.name
