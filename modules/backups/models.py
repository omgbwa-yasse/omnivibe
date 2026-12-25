"""Module 141 — one backup or import of one app for one entity."""
from __future__ import annotations

from django.conf import settings
from django.db import models


class BackupJob(models.Model):
    class Kind(models.TextChoices):
        BACKUP = "backup", "Sauvegarde"
        IMPORT = "import", "Import"

    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        RUNNING = "running", "En cours"
        READY = "ready", "Prête"              # backup written / import simulated
        DONE = "done", "Importée"
        FAILED = "failed", "Échec"

    entity = models.ForeignKey("omni_core.Entity", on_delete=models.CASCADE, related_name="+")
    module = models.CharField(max_length=60)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    progress = models.PositiveSmallIntegerField(default=0)
    automatic = models.BooleanField(default=False, help_text="Made by Omni just before a restore")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    manifest = models.JSONField(default=dict, blank=True)
    report = models.JSONField(default=dict, blank=True)
    error = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [models.Index(fields=["entity", "module", "kind"])]

    def __str__(self):
        return f"{self.get_kind_display()} {self.module} #{self.pk}"
