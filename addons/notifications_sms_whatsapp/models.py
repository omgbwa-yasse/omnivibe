"""Outbox of the add-on: every SMS or WhatsApp message, sent or not (journal, retries)."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class OutboundMessage(models.Model):
    CHANNELS = [("sms", "SMS"), ("whatsapp", "WhatsApp")]
    STATUSES = [("queued", _("queued")), ("sent", _("sent")), ("failed", _("failed"))]

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name="+")
    notification = models.ForeignKey("omni_notifications.Notification", on_delete=models.SET_NULL, null=True,
                                     blank=True, related_name="+")
    channel = models.CharField(max_length=10, choices=CHANNELS)
    phone = models.CharField(max_length=20)
    body = models.CharField(max_length=480)
    provider = models.CharField(max_length=20)
    status = models.CharField(max_length=10, choices=STATUSES, default="queued", db_index=True)
    provider_ref = models.CharField(max_length=80, blank=True)
    error = models.CharField(max_length=300, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    source = models.CharField(max_length=60, blank=True)          # e.g. notifications, payments, portal
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="+")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.channel} {self.phone}"
