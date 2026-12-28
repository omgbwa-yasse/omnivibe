from django.db import models
from django.utils.translation import gettext_lazy as _
from omni.vertical import VModel


class AssociationDocument(VModel):
    class Kind(models.TextChoices):
        STATUTE = "statute", _("Statutes")
        MINUTES = "minutes", _("Minutes")
        REPORT = "report", _("Report")
        DECISION = "decision", _("Decision")
        CERTIFICATE = "certificate", _("Certificate")
        OTHER = "other", _("Other")

    association = models.ForeignKey("omni_associations.Association", on_delete=models.CASCADE, related_name="+")
    section = models.ForeignKey("omni_associations.Section", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices, default=Kind.OTHER)
    title = models.CharField(_("title"), max_length=200)
    version = models.CharField(_("version"), max_length=30, default="1")
    file = models.FileField(_("file"), upload_to="associations/documents/", blank=True)
    public = models.BooleanField(_("public"), default=False)
    approved = models.BooleanField(_("approved"), default=False)
