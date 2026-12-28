"""What was filled in automatically on a lead, and from where."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Enrichment(SectorModel):
    lead = models.OneToOneField("omni_crm.Lead", on_delete=models.CASCADE, related_name="+", verbose_name=_("lead"))
    account = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+", verbose_name=_("company found"))
    domain = models.CharField(_("domain"), max_length=120, blank=True)
    tax_id = models.CharField(_("tax number (NIU)"), max_length=20, blank=True)
    trade_register = models.CharField(_("trade register (RCCM)"), max_length=40, blank=True)
    filled = models.JSONField(_("fields filled in"), default=dict)

    class Meta:
        ordering = ["-id"]
