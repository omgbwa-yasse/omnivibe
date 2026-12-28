"""Register of consents: one line per person and processing, with its proof and its history."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Consent(SectorModel):
    class State(models.TextChoices):
        GIVEN = "given", _("Given")
        WITHDRAWN = "withdrawn", _("Withdrawn")
        EXPIRED = "expired", _("Expired")

    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.CASCADE, related_name="+",
                                verbose_name=_("person"))
    processing = models.ForeignKey("omni_privacy.Processing", on_delete=models.PROTECT, related_name="+",
                                   verbose_name=_("processing"))
    channel = models.CharField(_("collected through"), max_length=60, help_text="formulaire, papier, site, téléphone…")
    wording = models.TextField(_("wording shown to the person"))
    proof = models.CharField(_("proof"), max_length=300, blank=True, help_text="référence du formulaire signé, IP…")
    given_at = models.DateTimeField(_("given at"))
    expires_on = models.DateField(_("valid until"), null=True, blank=True)
    withdrawn_at = models.DateTimeField(_("withdrawn at"), null=True, blank=True, editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.GIVEN, editable=False)

    class Meta:
        ordering = ["-given_at"]


class History(SectorModel):
    consent = models.ForeignKey(Consent, on_delete=models.CASCADE, related_name="history")
    at = models.DateTimeField(_("at"), auto_now_add=True)
    event = models.CharField(_("event"), max_length=20)
    by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                           related_name="+", verbose_name=_("by"))
    note = models.CharField(_("note"), max_length=300, blank=True)

    class Meta:
        ordering = ["-at"]
