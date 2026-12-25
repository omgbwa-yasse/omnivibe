from django.db import models

from omni.core.models import Entity


class DocumentText(models.Model):
    """Text extracted from the current version of an archived document (one row per document)."""

    class State(models.TextChoices):
        OK = "ok", "Indexé"
        EMPTY = "empty", "Aucun texte"
        UNSUPPORTED = "unsupported", "Format non lu"
        ERROR = "error", "Erreur de lecture"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    document = models.OneToOneField("omni_archives.Document", on_delete=models.CASCADE, related_name="fulltext")
    version = models.PositiveIntegerField()
    sha256 = models.CharField(max_length=64)
    state = models.CharField(max_length=12, choices=State.choices)
    text = models.TextField(blank=True)
    chars = models.PositiveIntegerField(default=0)
    indexed_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["entity", "state"])]

    def __str__(self) -> str:
        return f"{self.document_id} v{self.version}"
