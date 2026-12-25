from __future__ import annotations

from django.conf import settings
from django.db import models

from omni.core.models import Entity


class GeneratedFile(models.Model):
    """A Word, Excel, PDF or PowerPoint file made by the assistant for one person, who alone can download it."""

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    name = models.CharField(max_length=160)
    mime = models.CharField(max_length=100)
    data = models.BinaryField()
    document_id = models.CharField(max_length=64, blank=True)  # filed in Archivage (module 14)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.name


class ArchiveFolder(models.Model):
    """The heading of the filing plan (module 14) where one person's generated files are filed automatically."""

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    node_id = models.PositiveIntegerField()  # archives.FilingNode, without a hard dependency on module 14

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "user"], name="ai_skills_one_folder")]

    def __str__(self) -> str:
        return f"{self.user_id} → {self.node_id}"
