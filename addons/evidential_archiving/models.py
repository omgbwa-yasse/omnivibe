from django.db import models

from omni.core.models import Entity


class ChainHead(models.Model):
    """The last seal of an entity's chain (locked while a seal is added: one chain, no fork)."""

    entity = models.OneToOneField(Entity, on_delete=models.CASCADE, related_name="+")
    sequence = models.PositiveBigIntegerField(default=0)
    last_hash = models.CharField(max_length=64, default="0" * 64)


class Seal(models.Model):
    """The seal of one archived version: its fingerprint, linked to the previous seal (chained hashes)."""

    entity = models.ForeignKey(Entity, on_delete=models.PROTECT, related_name="+")
    version = models.OneToOneField("omni_archives.DocumentVersion", on_delete=models.PROTECT, related_name="seal")
    document_id = models.UUIDField(db_index=True)
    sequence = models.PositiveBigIntegerField()
    content_sha256 = models.CharField(max_length=64)
    previous_hash = models.CharField(max_length=64)
    chain_hash = models.CharField(max_length=64)
    sealed_at = models.DateTimeField()

    class Meta:
        ordering = ["entity", "sequence"]
        constraints = [models.UniqueConstraint(fields=["entity", "sequence"], name="evidential_seal_seq")]
        verbose_name = "scellement"


class Check(models.Model):
    """A verification of the chain and of the stored files, kept as evidence."""

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    at = models.DateTimeField(auto_now_add=True)
    checked = models.PositiveIntegerField(default=0)
    broken_chain = models.JSONField(default=list)      # sequences whose link does not hold
    altered_files = models.JSONField(default=list)     # sequences whose file no longer matches
    missing_files = models.JSONField(default=list)
    ok = models.BooleanField(default=True)

    class Meta:
        ordering = ["-at"]
