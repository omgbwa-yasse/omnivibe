"""Own table of the add-on: which record of module 14 went into which transfer slip of module 136."""

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class TransferredRecord(models.Model):
    entity = models.ForeignKey(Entity, on_delete=models.PROTECT, related_name="+")
    document_id = models.CharField(_("record of module 14"), max_length=64)
    slip = models.ForeignKey("omni_historical_archives.TransferSlip", on_delete=models.CASCADE, related_name="+")
    line = models.ForeignKey("omni_historical_archives.TransferLine", on_delete=models.CASCADE, related_name="+")
    proposed_at = models.DateTimeField(auto_now_add=True)
    integrated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "document_id"], name="hat_one_transfer")]

    def __str__(self) -> str:
        return f"{self.document_id} → {self.slip_id}"
