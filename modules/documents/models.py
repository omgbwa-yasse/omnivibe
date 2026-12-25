"""Module 121 — letterhead per entity and document templates (docs/02-fonctionnalites.md)."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class Letterhead(models.Model):
    """Header and mandatory mentions printed on every document of the entity."""

    entity = models.OneToOneField(Entity, on_delete=models.CASCADE, related_name="+", verbose_name=_("entity"))
    title = models.CharField(_("name printed in the header"), max_length=200, blank=True)
    lines = models.TextField(_("header lines"), blank=True, help_text=_("Address, phone, website: one per line."))
    footer = models.TextField(_("mandatory mentions"), blank=True,
                              help_text=_("Legal form, registration numbers, tax id…: "
                                          "printed at the foot of each page."))
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        verbose_name = _("letterhead")
        verbose_name_plural = _("letterheads")

    def __str__(self) -> str:
        return self.title


class DocumentTemplate(models.Model):
    """An entity's version of a template declared by a module (it overrides the delivered text)."""

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+", verbose_name=_("entity"))
    code = models.SlugField(_("code"), max_length=60)
    subject = models.CharField(_("subject"), max_length=200, blank=True)
    body = models.TextField(_("body"))
    is_active = models.BooleanField(_("active"), default=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        verbose_name = _("document template")
        verbose_name_plural = _("document templates")
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="documents_template_uniq_code")]

    def __str__(self) -> str:
        return self.code
