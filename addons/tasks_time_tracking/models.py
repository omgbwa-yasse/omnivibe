"""Time spent on tasks: a stopwatch per person and time entries."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Entry(SectorModel):
    task = models.ForeignKey("omni_tasks.Task", on_delete=models.CASCADE, related_name="+", verbose_name=_("task"))
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("person"))
    started_at = models.DateTimeField(_("started at"))
    ended_at = models.DateTimeField(_("ended at"), null=True, blank=True)
    minutes = models.PositiveIntegerField(_("minutes"), default=0, editable=False)
    note = models.CharField(_("what was done"), max_length=300, blank=True)

    class Meta:
        verbose_name_plural = _("time entries")
        ordering = ["-started_at"]
        constraints = [
            models.UniqueConstraint(fields=["user"], condition=Q(ended_at__isnull=True), name="one_running_timer"),
            models.CheckConstraint(condition=Q(ended_at__isnull=True) | Q(ended_at__gte=models.F("started_at")),
                                   name="timer_end_after_start")]
