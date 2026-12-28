"""Legal identifiers and web presence of a contact."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Profile(SectorModel):
    contact = models.OneToOneField("omni_contacts.Contact", on_delete=models.CASCADE, related_name="+",
                                   verbose_name=_("contact"))
    tax_id = models.CharField(_("tax number (NIU)"), max_length=20, blank=True)
    trade_register = models.CharField(_("trade register (RCCM)"), max_length=40, blank=True)
    legal_form = models.CharField(_("legal form"), max_length=40, blank=True, help_text="SA, SARL, SAS, GIE, ETS…")
    capital = models.DecimalField(_("share capital"), max_digits=16, decimal_places=0, null=True, blank=True)
    website = models.URLField(_("website"), blank=True)
    domain = models.CharField(_("domain"), max_length=120, blank=True, editable=False)
    linkedin = models.URLField(_("LinkedIn"), blank=True)
    facebook = models.URLField(_("Facebook"), blank=True)
    x = models.URLField(_("X / Twitter"), blank=True)
    instagram = models.URLField(_("Instagram"), blank=True)
    whatsapp = models.CharField(_("WhatsApp number"), max_length=30, blank=True)
    checked = models.JSONField(_("checks"), default=dict, editable=False)

    class Meta:
        ordering = ["-id"]
