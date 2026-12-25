"""A user's link to an outside calendar, the pairs of events, and the simulated outside calendar of the demo."""
from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models


class CalendarLink(models.Model):
    PROVIDERS = [("demo", "Agenda simulé"), ("google", "Google Agenda"), ("microsoft", "Outlook")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    entity_id = models.IntegerField(db_index=True)
    provider = models.CharField(max_length=10, choices=PROVIDERS)
    account = models.CharField(max_length=200, blank=True)          # e-mail of the outside account
    credentials = models.TextField(blank=True)                      # encrypted tokens (omni.core.secrets)
    cursor = models.TextField(blank=True)                           # sync token / delta link
    active = models.BooleanField(default=False)                     # true once the OAuth consent is given
    last_sync = models.DateTimeField(null=True, blank=True)
    error = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "entity_id"], name="uniq_calendar_link")]

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"


class Feed(models.Model):
    """The private ICS address of a user (read only)."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    entity_id = models.IntegerField()
    token = models.UUIDField(default=uuid.uuid4, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "entity_id"], name="uniq_calendar_feed")]

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"


class EventLink(models.Model):
    link = models.ForeignKey(CalendarLink, on_delete=models.CASCADE, related_name="events")
    event = models.ForeignKey("omni_calendar.Event", on_delete=models.CASCADE, related_name="+")
    external_id = models.CharField(max_length=300)
    external_etag = models.CharField(max_length=200, blank=True)
    omni_updated_at = models.DateTimeField()                        # Event.updated_at after our last write

    class Meta:
        constraints = [models.UniqueConstraint(fields=["link", "event"], name="uniq_eventlink_event"),
                       models.UniqueConstraint(fields=["link", "external_id"], name="uniq_eventlink_ext")]

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"


class DemoExternalEvent(models.Model):
    link = models.ForeignKey(CalendarLink, on_delete=models.CASCADE, related_name="+")
    external_id = models.CharField(max_length=40, default="", blank=True)
    title = models.CharField(max_length=200)
    start = models.DateTimeField()
    end = models.DateTimeField()
    location = models.CharField(max_length=200, blank=True)
    cancelled = models.BooleanField(default=False)
    version = models.PositiveIntegerField(default=1)
    updated_at = models.DateTimeField(auto_now=True)
    seq = models.PositiveIntegerField(default=0, db_index=True)     # change counter, the demo's « sync token »

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"
