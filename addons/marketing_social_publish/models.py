"""Publication of marketing contents on Facebook and Instagram through the Meta connector."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Publication(SectorModel):
    class State(models.TextChoices):
        SCHEDULED = "scheduled", _("Scheduled")
        PUBLISHED = "published", _("Published")
        FAILED = "failed", _("Failed")
        CANCELLED = "cancelled", _("Cancelled")

    content = models.OneToOneField("omni_marketing.ContentItem", on_delete=models.CASCADE, related_name="+",
                                   verbose_name=_("content"))
    account = models.ForeignKey("omni_communication_meta.MetaAccount", on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("Meta account"))
    scheduled_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
                                     verbose_name=_("scheduled by"))
    attempts = models.PositiveSmallIntegerField(_("attempts"), default=0, editable=False)
    post_id = models.CharField(_("post id"), max_length=80, blank=True, editable=False)
    error = models.CharField(_("error"), max_length=300, blank=True, editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.SCHEDULED,
                             editable=False)

    class Meta:
        ordering = ["-id"]
