"""Video-conference link of a calendar event."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Meeting(SectorModel):
    class Provider(models.TextChoices):
        JITSI = "jitsi", _("Jitsi (generated)")
        MEET = "meet", _("Google Meet")
        TEAMS = "teams", _("Microsoft Teams")
        ZOOM = "zoom", _("Zoom")
        OTHER = "other", _("Other")

    event = models.OneToOneField("omni_calendar.Event", on_delete=models.CASCADE, related_name="+",
                                 verbose_name=_("event"))
    provider = models.CharField(_("service"), max_length=6, choices=Provider.choices, default=Provider.JITSI)
    url = models.URLField(_("link"), max_length=400, blank=True)
    passcode = models.CharField(_("passcode"), max_length=40, blank=True)

    class Meta:
        ordering = ["-id"]
