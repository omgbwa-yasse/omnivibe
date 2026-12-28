from django.db import models

from omni.core.models import Entity, RecordAttachment


class AttachmentText(models.Model):
    """The text read in a file attached to a record of any module (core RecordAttachment)."""

    class State(models.TextChoices):
        OK = "ok", "Lu"
        EMPTY = "empty", "Aucun texte"
        UNSUPPORTED = "unsupported", "Type non lu"
        FAILED = "failed", "Échec"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    attachment = models.OneToOneField(RecordAttachment, on_delete=models.CASCADE, related_name="fulltext")
    res_model = models.CharField(max_length=100, db_index=True)
    res_id = models.CharField(max_length=40)
    state = models.CharField(max_length=12, choices=State.choices, default=State.OK)
    text = models.TextField(blank=True)
    error = models.CharField(max_length=300, blank=True)
    indexed_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "texte de pièce jointe"
        verbose_name_plural = "textes des pièces jointes"
        indexes = [models.Index(fields=["entity", "res_model"])]
