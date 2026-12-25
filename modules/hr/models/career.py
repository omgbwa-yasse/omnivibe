"""Assignments, career movements and exits (SD06, SD07, SD08) — pattern T4 (traced movement)."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity, OmniModel, Position, Unit

from .contract import Contract
from .employee import Employee
from .reference import ExitReason, Job


class JobAssignment(OmniModel):
    """Dated attachment of an employee to a unit / position / job. `acting` = interim (F12)."""
    class Kind(models.TextChoices):
        PRIMARY = "primary", _("Main assignment")
        ACTING = "acting", _("Acting (interim)")
        SECONDMENT = "secondment", _("Secondment")

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="assignments")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.PRIMARY)
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="+", verbose_name=_("unit"))
    position = models.ForeignKey(Position, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    job = models.ForeignKey(Job, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    starts_on = models.DateField(_("start"))
    ends_on = models.DateField(_("end"), null=True, blank=True)
    note = models.CharField(_("note"), max_length=200, blank=True)
    movement_id = models.UUIDField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("assignment")
        ordering = ["-starts_on"]
        indexes = [models.Index(fields=["employee", "kind", "starts_on"])]


class CareerMovement(OmniModel):
    class Kind(models.TextChoices):
        HIRE = "hire", _("Hiring")
        TRANSFER = "transfer", _("Transfer")
        PROMOTION = "promotion", _("Promotion")
        REGRADING = "regrading", _("Regrading")
        STEP_CHANGE = "step_change", _("Step change")
        POSITION_CHANGE = "position_change", _("Change of position")
        SECONDMENT = "secondment", _("Secondment")
        INTER_ENTITY = "inter_entity", _("Transfer to another entity")
        EXIT = "exit", _("Exit")

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SUBMITTED = "submitted", _("Awaiting approval")
        APPROVED = "approved", _("Approved")
        APPLIED = "applied", _("Applied")
        REJECTED = "rejected", _("Rejected")
        CANCELLED = "cancelled", _("Cancelled")

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="movements")
    kind = models.CharField(_("kind"), max_length=16, choices=Kind.choices)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    effective_on = models.DateField(_("effective on"))
    ends_on = models.DateField(_("end (secondment)"), null=True, blank=True)
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    position = models.ForeignKey(Position, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    job = models.ForeignKey(Job, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    category = models.CharField(_("new category"), max_length=20, blank=True)
    step = models.CharField(_("new step"), max_length=20, blank=True)
    base_salary = models.DecimalField(_("new base salary"), max_digits=14, decimal_places=2, null=True, blank=True)
    weekly_hours = models.DecimalField(_("new weekly hours"), max_digits=5, decimal_places=2, null=True, blank=True)
    target_entity = models.ForeignKey(Entity, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    target_organisation = models.CharField(_("host organisation"), max_length=150, blank=True)
    reason = models.TextField(_("reason"), blank=True)
    previous = models.JSONField(default=dict, blank=True, editable=False)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+", editable=False)
    applied_at = models.DateTimeField(null=True, blank=True, editable=False)
    rejection_reason = models.TextField(blank=True, editable=False)
    system_proposal = models.BooleanField(default=False, editable=False)

    class Meta:
        verbose_name = _("career movement")
        ordering = ["-effective_on", "-created_at"]
        indexes = [models.Index(fields=["entity", "status", "effective_on"]), models.Index(fields=["employee"])]
        constraints = [models.CheckConstraint(condition=~Q(status="rejected") | ~Q(rejection_reason=""),
                                              name="hr_movement_rejected_reason")]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} — {self.employee}"


class Exit(OmniModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        NOTIFIED = "notified", _("Notified")
        APPROVED = "approved", _("Approved")
        EFFECTIVE = "effective", _("Effective")
        CANCELLED = "cancelled", _("Cancelled")

    OPEN = (Status.DRAFT, Status.NOTIFIED, Status.APPROVED)

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="exits")
    contract = models.ForeignKey(Contract, on_delete=models.PROTECT, related_name="exits")
    reason = models.ForeignKey(ExitReason, on_delete=models.PROTECT, verbose_name=_("reason"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    notified_on = models.DateField(_("notified on"))
    proposed_notice_days = models.PositiveSmallIntegerField(default=0, editable=False)
    notice_days = models.PositiveSmallIntegerField(_("notice (days)"), default=0)
    notice_override_reason = models.CharField(_("reason for another notice"), max_length=200, blank=True)
    effective_on = models.DateField(_("last day"))
    motive = models.TextField(_("written motive"), blank=True)
    rehireable = models.BooleanField(_("rehireable"), null=True, blank=True)
    rehire_note = models.TextField(_("rehire note"), blank=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+", editable=False)
    cancel_reason = models.TextField(blank=True, editable=False)

    class Meta:
        verbose_name = _("exit")
        ordering = ["-effective_on"]
        indexes = [models.Index(fields=["entity", "status", "effective_on"])]

    def __str__(self) -> str:
        return f"{self.reason} — {self.employee}"
