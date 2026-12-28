from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Campaign(SectorModel):
    """A digitization campaign: which holdings, to what quality."""

    class State(models.TextChoices):
        PLANNED = "planned", _("Planned")
        RUNNING = "running", _("Running")
        CLOSED = "closed", _("Closed")

    name = models.CharField(_("name"), max_length=150)
    purpose = models.TextField(_("purpose"), blank=True, help_text="Sauvegarde, communication en ligne, exposition…")
    min_dpi = models.PositiveSmallIntegerField(_("minimum resolution (dpi)"), default=300)
    colour = models.BooleanField(_("colour required"), default=True)
    access_width = models.PositiveSmallIntegerField(_("width of the access copies (px)"), default=1600)
    state = models.CharField(_("state"), max_length=8, choices=State.choices, default=State.PLANNED)

    class Meta:
        ordering = ["-id"]
        verbose_name = _("digitization campaign")


class Job(SectorModel):
    """One unit of description to digitize within a campaign: capture, quality control, deposit."""

    class State(models.TextChoices):
        TO_SCAN = "to_scan", _("To scan")
        SCANNED = "scanned", _("Scanned, to check")
        REJECTED = "rejected", _("Rejected by the check")
        DEPOSITED = "deposited", _("Deposited")

    campaign = models.ForeignKey(Campaign, on_delete=models.PROTECT, related_name="jobs", verbose_name=_("campaign"))
    unit = models.ForeignKey("omni_historical_archives.DescriptionUnit", on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("unit of description"))
    pages_expected = models.PositiveIntegerField(_("pages expected"), null=True, blank=True)
    operator = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="+", verbose_name=_("operator"))
    checked_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+", verbose_name=_("checked by"), editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.TO_SCAN)
    qc_notes = models.TextField(_("check notes"), blank=True)
    deposited_at = models.DateTimeField(_("deposited at"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["campaign", "id"]
        verbose_name = _("digitization job")


def _image_path(instance, filename):
    return f"historical_archives_digitization/{instance.job.entity_id}/{instance.job_id}/{instance.rank:05d}"


class Image(models.Model):
    """A captured page waiting for the check (removed once deposited as a digital object of module 136)."""

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="images")
    rank = models.PositiveIntegerField()
    filename = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=60)
    file = models.FileField(upload_to=_image_path, max_length=300)
    width = models.PositiveIntegerField()
    height = models.PositiveIntegerField()
    dpi = models.PositiveSmallIntegerField(null=True)
    issues = models.JSONField(default=list)

    class Meta:
        ordering = ["job", "rank"]
        constraints = [models.UniqueConstraint(fields=["job", "rank"], name="ha_digit_image_rank")]
