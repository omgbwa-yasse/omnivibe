"""Links between associations and the Projects module."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class AssociationProject(SectorModel):
    association = models.ForeignKey(
        "omni_associations.Association",
        on_delete=models.CASCADE,
        related_name="+",
        verbose_name=_("association"),
    )
    section = models.ForeignKey(
        "omni_associations.Section",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("section"),
    )
    project = models.ForeignKey(
        "omni_projects.Project",
        on_delete=models.CASCADE,
        related_name="+",
        verbose_name=_("project"),
    )
    role = models.CharField(_("role"), max_length=80, blank=True)
    notes = models.TextField(_("notes"), blank=True)

    class Meta:
        ordering = ["project", "association"]
        constraints = [
            models.UniqueConstraint(fields=["association", "project"], name="assoc_project_once"),
        ]
