from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class ExportSchedule(SectorModel):
    """A dashboard sent as PowerPoint or Excel by e-mail, every week or month (the PDF stays the module's)."""

    class Format(models.TextChoices):
        PPTX = "pptx", "PowerPoint"
        XLSX = "xlsx", "Excel"

    class Frequency(models.TextChoices):
        WEEKLY = "weekly", _("Every Monday")
        MONTHLY = "monthly", _("The 1st of the month")

    dashboard = models.ForeignKey("omni_dashboards.Dashboard", on_delete=models.CASCADE, related_name="+",
                                  verbose_name=_("dashboard"))
    format = models.CharField(_("format"), max_length=4, choices=Format.choices, default=Format.PPTX)
    frequency = models.CharField(_("frequency"), max_length=8, choices=Frequency.choices, default=Frequency.WEEKLY)
    recipients = models.TextField(_("recipients"), help_text="Adresses séparées par des virgules")
    is_active = models.BooleanField(_("active"), default=True)
    last_sent = models.DateField(_("last sent"), null=True, blank=True)

    class Meta:
        ordering = ["dashboard", "format"]
        verbose_name = _("export schedule")
