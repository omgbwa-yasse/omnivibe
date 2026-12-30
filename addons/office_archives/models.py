"""Own table of the add-on: which record of module 14 holds the copy of an office document."""
from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel


class ArchivedCopy(VModel):
    class Format(models.TextChoices):
        PDFA = "pdfa", _("PDF/A")
        TIFF = "tiff", _("TIFF")
        ORIGINAL = "original", _("Original format")

    document = models.OneToOneField("omni_office.Document", on_delete=models.CASCADE, related_name="archived_copy",
                                    verbose_name=_("document"))
    record_id = models.CharField(_("record of module 14"), max_length=64)
    format = models.CharField(_("format"), max_length=10, choices=Format.choices)
    stamp = models.CharField(_("fingerprint of the filed content"), max_length=64, editable=False)
    filed_at = models.DateTimeField(_("filed at"))
    filed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+",
                                 verbose_name=_("filed by"))

    class Meta:
        verbose_name = _("archived copy")
        verbose_name_plural = _("archived copies")

    def __str__(self) -> str:
        return f"{self.document_id} → {self.record_id}"
