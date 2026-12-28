"""Chat bubble for a website, feeding the unified inbox (module 73)."""
from __future__ import annotations

import secrets

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


def _key() -> str:
    return secrets.token_urlsafe(16)


class Widget(SectorModel):
    channel = models.OneToOneField("omni_communication.InboxChannel", on_delete=models.PROTECT, related_name="+",
                                   verbose_name=_("inbox channel"))
    key = models.CharField(_("public key"), max_length=40, unique=True, default=_key, editable=False)
    allowed_origins = models.JSONField(_("allowed websites"), default=list, blank=True,
                                       help_text='["www.exemple.cm"] — vide : tous les sites')
    title = models.CharField(_("title"), max_length=80, default="Discutons !")
    greeting = models.CharField(_("greeting"), max_length=300, default="Bonjour, comment pouvons-nous vous aider ?")
    color = models.CharField(_("colour"), max_length=7, default="#2563eb")
    ask_email = models.BooleanField(_("ask the e-mail first"), default=True)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["-id"]


class Session(SectorModel):
    widget = models.ForeignKey(Widget, on_delete=models.CASCADE, related_name="sessions")
    token = models.CharField(_("visitor key"), max_length=40, unique=True, default=_key, editable=False)
    name = models.CharField(_("name"), max_length=150, blank=True)
    email = models.EmailField(_("e-mail"), blank=True)
    conversation = models.ForeignKey("omni_communication.Conversation", null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name="+", editable=False)
    page = models.CharField(_("page"), max_length=300, blank=True)
    last_seen_at = models.DateTimeField(_("last seen"), auto_now=True)

    class Meta:
        ordering = ["-last_seen_at"]
