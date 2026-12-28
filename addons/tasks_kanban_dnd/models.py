"""Order of the cards on the Kanban board (the column is the task's own status)."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Card(SectorModel):
    task = models.OneToOneField("omni_tasks.Task", on_delete=models.CASCADE, related_name="+", verbose_name=_("task"))
    rank = models.FloatField(_("rank"), default=0)

    class Meta:
        ordering = ["rank"]
