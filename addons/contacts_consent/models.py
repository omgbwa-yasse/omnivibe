"""Contact preferences per channel (may we write, text or call this person?)."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel

CHANNELS = [("email", _("E-mail")), ("sms", _("SMS")), ("whatsapp", _("WhatsApp")), ("phone", _("Phone call")),
            ("post", _("Post"))]


class Preference(SectorModel):
    class Purpose(models.TextChoices):
        MARKETING = "marketing", _("Offers and news")
        SERVICE = "service", _("Service messages (orders, appointments, invoices)")

    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.CASCADE, related_name="+",
                                verbose_name=_("contact"))
    channel = models.CharField(_("channel"), max_length=10, choices=CHANNELS)
    purpose = models.CharField(_("purpose"), max_length=10, choices=Purpose.choices, default=Purpose.MARKETING)
    allowed = models.BooleanField(_("allowed"))
    source = models.CharField(_("source"), max_length=120, help_text="formulaire, appel, réponse STOP, import…")
    proof = models.CharField(_("proof"), max_length=300, blank=True)

    class Meta:
        ordering = ["contact", "channel", "purpose"]
        constraints = [models.UniqueConstraint(fields=["contact", "channel", "purpose"], name="contact_pref_uniq")]


class Change(SectorModel):
    preference = models.ForeignKey(Preference, on_delete=models.CASCADE, related_name="changes")
    at = models.DateTimeField(_("at"), auto_now_add=True)
    allowed = models.BooleanField(_("allowed"))
    source = models.CharField(_("source"), max_length=120)
    by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                           related_name="+", verbose_name=_("by"))

    class Meta:
        ordering = ["-at"]
