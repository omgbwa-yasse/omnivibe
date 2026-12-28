from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Batch(SectorModel):
    """A scanning batch: files from the scanner, split into documents and filed in one heading."""

    class Separator(models.TextChoices):
        QR = "qr", _("Separator sheet with QR code")
        BLANK = "blank", _("Blank page")
        FILE = "file", _("One document per file")

    class State(models.TextChoices):
        OPEN = "open", _("Open")
        DONE = "done", _("Processed")

    name = models.CharField(_("name"), max_length=120)
    node = models.ForeignKey("omni_archives.FilingNode", on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("heading"))
    separator = models.CharField(_("separation"), max_length=6, choices=Separator.choices, default=Separator.QR)
    title_prefix = models.CharField(_("title of the documents"), max_length=120, blank=True,
                                    help_text="Ex. « Courrier arrivé » ; le numéro d'ordre est ajouté")
    confidential = models.BooleanField(_("confidential"), default=False)
    state = models.CharField(_("state"), max_length=5, choices=State.choices, default=State.OPEN)
    pages = models.PositiveIntegerField(_("pages"), default=0)
    documents = models.PositiveIntegerField(_("documents"), default=0)
    errors = models.JSONField(_("errors"), default=list, blank=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = _("scanning batch")


class BatchDocument(models.Model):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="items")
    document_id = models.UUIDField()
    title = models.CharField(max_length=255)
    pages = models.PositiveIntegerField()
    source = models.CharField(max_length=255)

    class Meta:
        ordering = ["pk"]
