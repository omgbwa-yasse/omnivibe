"""Printed visitor badges with a QR code."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Badge(SectorModel):
    visit = models.OneToOneField("omni_visitors.Visit", on_delete=models.CASCADE, related_name="+",
                                 verbose_name=_("visit"))
    token = models.CharField(_("code"), max_length=40, unique=True, editable=False)
    valid_until = models.DateTimeField(_("valid until"), editable=False)
    printed_at = models.DateTimeField(_("printed at"), null=True, blank=True, editable=False)
    returned = models.BooleanField(_("returned"), default=False, editable=False)

    class Meta:
        ordering = ["-id"]
