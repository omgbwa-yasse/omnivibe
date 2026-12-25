"""Own table of the add-on: which version of a workspace document was filed as which record of module 14."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class FiledDocument(models.Model):
    entity = models.ForeignKey(Entity, on_delete=models.PROTECT, related_name="+")
    workplace_document = models.ForeignKey("omni_workplaces.Document", on_delete=models.CASCADE, related_name="+",
                                           verbose_name=_("workspace document"))
    record_id = models.CharField(_("record of module 14"), max_length=64)
    sha256 = models.CharField(_("SHA-256"), max_length=64)
    filed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    filed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["workplace_document"], name="wpa_filed_once")]

    def __str__(self) -> str:
        return f"{self.workplace_document_id} → {self.record_id}"
