"""Hooks received from outside, actions sent outside, and their journals."""
from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models


class InboundHook(models.Model):
    entity_id = models.IntegerField(db_index=True)
    name = models.CharField(max_length=120)
    code = models.SlugField(max_length=40)                       # in the event: hook = <code>
    token = models.UUIDField(default=uuid.uuid4, unique=True)
    secret = models.TextField(blank=True)                        # encrypted; when set, the body must be signed
    start_code = models.CharField(max_length=40, blank=True)     # circuit started directly, if any
    active = models.BooleanField(default=True)
    received = models.PositiveIntegerField(default=0)
    last_received_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity_id", "code"], name="uniq_inbound_code")]

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"


class InboundCall(models.Model):
    hook = models.ForeignKey(InboundHook, on_delete=models.CASCADE, related_name="calls")
    at = models.DateTimeField(auto_now_add=True, db_index=True)
    status = models.CharField(max_length=8, choices=[("ok", "Reçu"), ("refused", "Refusé")])
    data = models.JSONField(default=dict)
    result = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-at", "-pk"]

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"


class OutboundAction(models.Model):
    PRESETS = [("slack", "Slack"), ("teams", "Microsoft Teams"), ("google_chat", "Google Chat"),
               ("json", "API (JSON)")]

    entity_id = models.IntegerField(db_index=True)
    name = models.CharField(max_length=120)
    event = models.CharField(max_length=120)                     # exact event, or prefix ending with « * »
    conditions = models.JSONField(default=list, blank=True)      # same as the triggers of module 16
    preset = models.CharField(max_length=12, choices=PRESETS, default="slack")
    url = models.TextField()                                     # encrypted (a Slack address is a secret)
    host = models.CharField(max_length=200)                      # shown instead of the address
    template = models.TextField()                                # {field} replaced by the event's values
    secret = models.TextField(blank=True)                        # encrypted; signs the body (X-Omni-Signature)
    active = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"


class OutboundRun(models.Model):
    STATUSES = [("pending", "En attente"), ("done", "Envoyé"), ("simulated", "Prêt (démonstration)"),
                ("failed", "En échec")]

    action = models.ForeignKey(OutboundAction, on_delete=models.CASCADE, related_name="runs")
    event = models.CharField(max_length=120)
    object_id = models.CharField(max_length=64, blank=True)
    body = models.TextField()
    status = models.CharField(max_length=10, choices=STATUSES, default="pending", db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    response_code = models.PositiveSmallIntegerField(null=True)
    error = models.CharField(max_length=300, blank=True)
    next_try_at = models.DateTimeField(null=True, blank=True, db_index=True)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-at", "-pk"]

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"
