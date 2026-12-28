"""Evidential archive of issued invoices: canonical content, chained SHA-256 seal, retention."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Sealed(SectorModel):
    document = models.OneToOneField("omni_sales.SalesDocument", on_delete=models.PROTECT, related_name="+",
                                    verbose_name=_("invoice"))
    sequence = models.PositiveIntegerField(_("sequence"), editable=False)
    content = models.JSONField(_("archived content"), editable=False)
    sha256 = models.CharField(_("seal (SHA-256)"), max_length=64, editable=False)
    previous = models.CharField(_("previous seal"), max_length=64, blank=True, editable=False)
    retain_until = models.DateField(_("kept until"), editable=False)
    verified_at = models.DateTimeField(_("last check"), null=True, blank=True, editable=False)
    verified_ok = models.BooleanField(_("intact"), default=True, editable=False)

    class Meta:
        ordering = ["sequence"]
        constraints = [models.UniqueConstraint(fields=["entity", "sequence"], name="einv_arch_seq_uniq")]
