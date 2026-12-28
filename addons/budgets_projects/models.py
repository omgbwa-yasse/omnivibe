"""Budget of a project by nature, followed with the analytic lines of the project's section."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class ProjectBudget(SectorModel):
    project = models.ForeignKey("omni_projects.Project", on_delete=models.CASCADE, related_name="+")
    section = models.ForeignKey("omni_analytic.Section", on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("analytic section"))
    nature = models.CharField(_("nature"), max_length=100, help_text="Personnel, sous-traitance, matériel…")
    account_prefix = models.CharField(_("accounts starting with"), max_length=20, default="6")
    planned = money(_("planned"))
    actual = money(_("actual"), editable=False)
    alert_percent = models.PositiveSmallIntegerField(_("alert at (%)"), default=90)
    refreshed_at = models.DateTimeField(_("refreshed at"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["project", "nature"]
        constraints = [models.UniqueConstraint(fields=["project", "nature"], name="pbud_uniq")]

    @property
    def rate(self):
        return round(self.actual * 100 / self.planned, 1) if self.planned else 0
