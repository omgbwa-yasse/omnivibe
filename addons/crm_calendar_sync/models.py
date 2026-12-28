"""Link between a CRM activity and its calendar event."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Link(SectorModel):
    activity = models.OneToOneField("omni_crm.Activity", on_delete=models.CASCADE, related_name="+",
                                    verbose_name=_("activity"))
    event = models.OneToOneField("omni_calendar.Event", on_delete=models.CASCADE, related_name="+",
                                 verbose_name=_("event"))
    error = models.CharField(_("last error"), max_length=300, blank=True)

    class Meta:
        ordering = ["-id"]
