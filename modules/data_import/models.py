"""Module 123 — one import (draft after analysis, then done)."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class ImportJob(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Analysed")
        DONE = "done", _("Imported")

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+", verbose_name=_("entity"))
    importer = models.CharField(_("import type"), max_length=60)
    file_name = models.CharField(_("file"), max_length=255)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT)
    headers = models.JSONField(default=list)
    rows = models.JSONField(default=list)            # parsed cells; emptied once the import is done
    mapping = models.JSONField(default=dict)         # field → column index
    total = models.PositiveIntegerField(default=0)
    created = models.PositiveIntegerField(default=0)
    failed = models.PositiveIntegerField(default=0)
    errors = models.JSONField(default=list)          # [{row, messages}], first 200
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("import")
        verbose_name_plural = _("imports")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.importer} — {self.file_name}"
