"""Links between associations and the Tasks module."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class AssociationTask(SectorModel):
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
    task = models.ForeignKey(
        "omni_tasks.Task",
        on_delete=models.CASCADE,
        related_name="+",
        verbose_name=_("task"),
    )
    role = models.CharField(_("role"), max_length=80, blank=True)
    notes = models.TextField(_("notes"), blank=True)

    class Meta:
        ordering = ["task", "association"]
        constraints = [
            models.UniqueConstraint(fields=["association", "task"], name="assoc_task_once"),
        ]
