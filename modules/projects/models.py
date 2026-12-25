"""Projects, members, milestones, task links and budget entries (docs/04-classes.md)."""
from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, Unit


class Project(OmniModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        ACTIVE = "active", _("Active")
        ON_HOLD = "on_hold", _("On hold")
        CLOSED = "closed", _("Closed")
        CANCELLED = "cancelled", _("Cancelled")

    code = models.CharField(_("code"), max_length=20, editable=False)
    name = models.CharField(_("name"), max_length=200)
    description = models.TextField(_("description"), max_length=5000, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    start_date = models.DateField(_("start date"))
    end_date = models.DateField(_("planned end"))
    budget_amount = models.DecimalField(_("budget"), max_digits=14, decimal_places=2, default=Decimal("0"))
    currency = models.CharField(_("currency"), max_length=3, default="XAF")
    manager = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="managed_projects",
                                verbose_name=_("project manager"))
    carrying_unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT,
                                      related_name="projects", verbose_name=_("carrying unit"))
    closed_at = models.DateTimeField(_("closed at"), null=True, blank=True, editable=False)
    hold_reason = models.CharField(_("hold reason"), max_length=500, blank=True, editable=False)
    cancel_reason = models.CharField(_("cancellation reason"), max_length=500, blank=True, editable=False)
    cancelled_at = models.DateTimeField(_("cancelled at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("project")
        verbose_name_plural = _("projects")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "code"], name="project_code_per_entity"),
            models.CheckConstraint(condition=Q(end_date__gte=models.F("start_date")), name="project_end_after_start"),
            models.CheckConstraint(condition=Q(budget_amount__gte=0), name="project_budget_positive"),
        ]
        indexes = [models.Index(fields=["entity", "status"]), models.Index(fields=["entity", "manager"])]

    def __str__(self) -> str:
        return f"{self.code} — {self.name}"

    @property
    def is_open(self) -> bool:
        return self.status not in (self.Status.CLOSED, self.Status.CANCELLED)


class ProjectMember(models.Model):
    class Role(models.TextChoices):
        MANAGER = "manager", _("Project manager")
        MEMBER = "member", _("Member")
        OBSERVER = "observer", _("Observer")

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="project_memberships")
    role = models.CharField(_("role"), max_length=10, choices=Role.choices, default=Role.MEMBER)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("project member")
        verbose_name_plural = _("project members")
        constraints = [models.UniqueConstraint(fields=["project", "user"], name="project_member_once")]

    def __str__(self) -> str:
        return f"{self.user} ({self.get_role_display()})"


class Milestone(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        REACHED = "reached", _("Reached")
        MISSED = "missed", _("Missed")

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="milestones")
    name = models.CharField(_("name"), max_length=200)
    due_date = models.DateField(_("due date"))
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.PENDING,
                              editable=False)
    order = models.PositiveIntegerField(_("order"), default=1)
    reached_at = models.DateTimeField(_("reached at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("milestone")
        verbose_name_plural = _("milestones")
        ordering = ["order"]
        constraints = [models.UniqueConstraint(fields=["project", "order"], name="milestone_order_once")]

    def __str__(self) -> str:
        return self.name


class ProjectTask(models.Model):
    """Link to a task of module 12; the task itself is never modified or deleted here (H3)."""
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="task_links")
    task = models.ForeignKey("omni_tasks.Task", on_delete=models.PROTECT, related_name="project_links")
    milestone = models.ForeignKey(Milestone, null=True, blank=True, on_delete=models.SET_NULL,
                                  related_name="task_links")
    linked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("project task")
        verbose_name_plural = _("project tasks")
        constraints = [models.UniqueConstraint(fields=["task"], name="task_linked_to_one_project")]

    def __str__(self) -> str:
        return str(self.task)


class BudgetEntry(models.Model):
    """A real expense; immutable (a correction is a new entry)."""
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="budget_entries")
    incurred_on = models.DateField(_("date"))
    label = models.CharField(_("label"), max_length=200)
    amount = models.DecimalField(_("amount"), max_digits=14, decimal_places=2)
    category = models.CharField(_("category"), max_length=80, blank=True)
    entered_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("budget entry")
        verbose_name_plural = _("budget entries")
        ordering = ["-incurred_on", "-created_at"]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="budget_entry_positive")]
        indexes = [models.Index(fields=["project", "incurred_on"])]

    def __str__(self) -> str:
        return f"{self.incurred_on} {self.label} {self.amount}"
