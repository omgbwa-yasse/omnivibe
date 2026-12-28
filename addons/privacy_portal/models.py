"""Data-subject requests filed on the customer portal: which contact filed which request of module privacy."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class OnlineRequest(SectorModel):
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.CASCADE, related_name="+",
                                verbose_name=_("contact"))
    request = models.OneToOneField("omni_privacy.SubjectRequest", on_delete=models.CASCADE, related_name="+",
                                   verbose_name=_("request"))

    class Meta:
        ordering = ["-id"]
