"""Module 5 — one notification per recipient (docs/06-classes.md)."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class Notification(models.Model):
    """Stored in-app notification; the title is rendered at creation in the recipient's language."""

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+", verbose_name=_("entity"))
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications",
                                  verbose_name=_("recipient"))
    kind = models.CharField(_("kind"), max_length=40)              # rule code, e.g. mail_assigned
    event = models.CharField(_("event"), max_length=60)            # bus event, e.g. mail.assigned
    title = models.CharField(_("title"), max_length=200)          # fallback text, server language
    params = models.JSONField(default=dict, blank=True)           # for translation by the client (kind + params)
    link = models.CharField(_("link"), max_length=200, blank=True)
    object_type = models.CharField(max_length=60, blank=True)
    object_id = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    read_at = models.DateTimeField(_("read at"), null=True, blank=True)
    emailed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("notification")
        verbose_name_plural = _("notifications")
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["recipient", "read_at"], name="notif_recipient_read")]

    def __str__(self) -> str:
        return self.title


class Activity(models.Model):
    """Activity feed: one line per record created in any application of an entity (listener, no app changes)."""

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+", verbose_name=_("entity"))
    app = models.CharField(_("application"), max_length=60, db_index=True)  # module name, e.g. projects
    model = models.CharField(max_length=60)
    action = models.CharField(_("action"), max_length=10, default="created")  # created, updated, deleted
    object_id = models.CharField(max_length=64)
    label = models.CharField(_("label"), max_length=200)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                              related_name="+")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["entity", "-created_at"])]
        verbose_name = _("activity")

    def __str__(self) -> str:
        return f"{self.app} · {self.label}"
