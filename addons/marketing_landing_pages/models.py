"""Public landing pages of the marketing campaigns."""
from __future__ import annotations

import secrets

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


def _slug() -> str:
    return secrets.token_urlsafe(6).lower().replace("_", "").replace("-", "")[:8]


class Page(SectorModel):
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PUBLISHED = "published", _("Online")
        ARCHIVED = "archived", _("Offline")

    title = models.CharField(_("title"), max_length=200)
    slug = models.SlugField(_("address"), max_length=60, unique=True, default=_slug,
                            help_text="adresse publique : /lp/<adresse>")
    campaign = models.ForeignKey("omni_marketing.Campaign", null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="+", verbose_name=_("campaign"))
    form = models.ForeignKey("omni_crm.CaptureForm", null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="+", verbose_name=_("CRM capture form"))
    headline = models.CharField(_("headline"), max_length=200)
    subheadline = models.CharField(_("sub-headline"), max_length=300, blank=True)
    image_url = models.URLField(_("main image"), max_length=500, blank=True)
    sections = models.JSONField(_("sections"), default=list, blank=True,
                                help_text='[{"title": "…", "text": "…"}, …] — bénéfices, témoignages, questions…')
    button = models.CharField(_("button"), max_length=60, default="Je suis intéressé(e)")
    color = models.CharField(_("colour"), max_length=7, default="#2563eb")
    thanks = models.CharField(_("thank-you message"), max_length=300, default="Merci ! Nous vous recontactons très vite.")
    visits = models.PositiveIntegerField(_("visits"), default=0, editable=False)
    conversions = models.PositiveIntegerField(_("conversions"), default=0, editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.DRAFT)

    class Meta:
        ordering = ["-id"]
