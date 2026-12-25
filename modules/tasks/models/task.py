"""Task (docs/06-classes.md). State changes go through `services.task` only."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

from omni.core.models import OmniModel, Unit


class Task(OmniModel):
    class Status(models.TextChoices):
        TODO = "todo", _("To do")
        IN_PROGRESS = "in_progress", _("In progress")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", pgettext_lazy("task status", "Cancelled")

    class Priority(models.TextChoices):
        LOW = "low", _("Low")
        NORMAL = "normal", _("Normal")
        HIGH = "high", _("High")

    OPEN = (Status.TODO, Status.IN_PROGRESS)

    title = models.CharField(_("title"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.TODO, editable=False)
    priority = models.CharField(_("priority"), max_length=8, choices=Priority.choices, default=Priority.NORMAL)
    due_on = models.DateField(_("due on"), null=True, blank=True)
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="omni_tasks", verbose_name=_("assignee"))
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="tasks",
                             verbose_name=_("unit"))
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="subtasks",
                               verbose_name=_("parent task"))
    # Object of another module this task is about, without a foreign key (no code dependency).
    source_type = models.CharField(max_length=60, blank=True, editable=False)
    source_id = models.CharField(max_length=64, blank=True, editable=False)
    source_label = models.CharField(max_length=120, blank=True, editable=False)
    cancel_reason = models.TextField(_("cancel reason"), blank=True, editable=False)
    completed_at = models.DateTimeField(_("completed at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("task")
        verbose_name_plural = _("tasks")
        ordering = ["due_on", "-created_at"]
        constraints = [
            models.CheckConstraint(condition=~Q(status="cancelled") | ~Q(cancel_reason=""),
                                   name="task_cancelled_has_reason"),
            models.CheckConstraint(condition=Q(source_type="") | ~Q(source_id=""), name="task_source_complete"),
        ]
        indexes = [
            models.Index(fields=["entity", "status"]),
            models.Index(fields=["entity", "assignee", "status"]),
            models.Index(fields=["entity", "unit", "status"]),
            models.Index(fields=["entity", "source_type", "source_id"]),
        ]

    def __str__(self) -> str:
        return self.title

    @property
    def is_open(self) -> bool:
        return self.status in self.OPEN

    @property
    def overdue(self) -> bool:
        return bool(self.due_on and self.is_open and self.due_on < timezone.localdate())
