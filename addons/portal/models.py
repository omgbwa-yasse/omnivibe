"""Portal sign-in: one-time codes and sessions. Only hashes are stored, never the code or the session key."""
from __future__ import annotations

from django.db import models

from omni.core.models import Entity


class PortalCode(models.Model):
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.CASCADE, related_name="+")
    ident = models.CharField(max_length=200)            # address or number the code was sent to
    code_hash = models.CharField(max_length=64)
    attempts = models.PositiveSmallIntegerField(default=0)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    def __str__(self) -> str:
        return f"code {self.contact_id}"


class PortalSession(models.Model):
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.CASCADE, related_name="+")
    key_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(null=True, blank=True)
    ip = models.CharField(max_length=45, blank=True)

    def __str__(self) -> str:
        return f"session {self.contact_id}"


class OnlineOrder(models.Model):
    """A booking or purchase made on a public page (tickets, appointment, trip), paid online."""

    STATUSES = [("pending", "En attente de paiement"), ("paid", "Payée"), ("expired", "Expirée"),
                ("failed", "À rembourser")]

    token = models.UUIDField(unique=True, editable=False)
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    offer = models.CharField(max_length=40)
    item_ref = models.CharField(max_length=64)
    title = models.CharField(max_length=200)
    quantity = models.PositiveSmallIntegerField(default=1)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    data = models.JSONField(default=dict, blank=True)          # choices of the offer (slot, seat, stops…)
    held = models.JSONField(default=list, blank=True)          # what is reserved until payment
    records = models.JSONField(default=list, blank=True)       # what was issued: [{kind, id, label}]
    status = models.CharField(max_length=10, choices=STATUSES, default="pending", db_index=True)
    message = models.CharField(max_length=300, blank=True)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.title} ×{self.quantity}"
