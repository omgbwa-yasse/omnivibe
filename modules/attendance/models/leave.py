"""Leave of module 33: balances and their traced movements, requests, approval delegations."""
from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel

from .reference import AbsenceType


class LeaveBalance(OmniModel):
    """F08 — one counter per employee, type and reference period; its value is the sum of its movements."""
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="leave_balances")
    absence_type = models.ForeignKey(AbsenceType, on_delete=models.PROTECT, related_name="balances")
    period_start = models.DateField(_("reference period from"))
    period_end = models.DateField(_("until"))

    class Meta:
        ordering = ["-period_start"]
        constraints = [models.UniqueConstraint(fields=["employee", "absence_type", "period_start"],
                                               name="att_balance_unique")]


class BalanceMovement(OmniModel):
    """Pattern T4 — every change of a balance, never edited (a mistake is reversed by another movement)."""

    class Kind(models.TextChoices):
        INITIAL = "initial", _("Opening balance")
        ACCRUAL = "accrual", _("Accrual")
        TAKEN = "taken", _("Taken")
        RETURNED = "returned", _("Returned (cancellation)")
        CARRY = "carry", _("Carried over")
        EXPIRY = "expiry", _("Expired")
        ADJUST = "adjust", _("Adjustment")
        BANKED = "banked", _("Overtime banked")

    balance = models.ForeignKey(LeaveBalance, on_delete=models.CASCADE, related_name="movements")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices)
    days = models.DecimalField(_("days (or hours)"), max_digits=7, decimal_places=2)
    on = models.DateField(_("date"))
    reason = models.CharField(_("reason"), max_length=255, blank=True)
    key = models.CharField(max_length=60, blank=True, help_text="Idempotency key of scheduled movements.")
    request = models.ForeignKey("LeaveRequest", null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="movements")
    approved = models.BooleanField(_("approved"), default=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="+")

    class Meta:
        ordering = ["on", "created_at"]
        constraints = [models.UniqueConstraint(fields=["balance", "key"], condition=~models.Q(key=""),
                                               name="att_movement_key_unique")]


class LeaveRequest(OmniModel):
    """F09–F12 — absence request, two approval levels (line manager, then HR when required)."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SUBMITTED = "submitted", _("Submitted")
        MANAGER_APPROVED = "manager_ok", _("Approved by the manager")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")
        CANCEL_REQUESTED = "cancel_req", _("Cancellation requested")
        CANCELLED = "cancelled", _("Cancelled")

    number = models.CharField(_("number"), max_length=40, blank=True)
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="leave_requests")
    absence_type = models.ForeignKey(AbsenceType, on_delete=models.PROTECT, related_name="requests")
    starts_on = models.DateField(_("from"))
    start_afternoon = models.BooleanField(_("starts in the afternoon"), default=False)
    ends_on = models.DateField(_("until"))
    end_morning = models.BooleanField(_("ends at noon"), default=False)
    hours = models.DecimalField(_("hours (hourly types)"), max_digits=6, decimal_places=2, null=True, blank=True)
    days = models.DecimalField(_("days due"), max_digits=6, decimal_places=2, default=Decimal("0"))
    reason = models.TextField(_("reason"), blank=True)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.DRAFT)
    submitted_at = models.DateTimeField(null=True, blank=True)
    manager_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")
    manager_at = models.DateTimeField(null=True, blank=True)
    hr_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="+")
    hr_at = models.DateTimeField(null=True, blank=True)
    decision_note = models.CharField(_("decision note"), max_length=255, blank=True)
    attachment = models.FileField(upload_to="attendance/justifications/%Y/%m", blank=True)
    attachment_name = models.CharField(max_length=255, blank=True)
    collective_key = models.CharField(max_length=40, blank=True, help_text="F18: same key for a collective absence.")

    class Meta:
        ordering = ["-starts_on"]
        indexes = [models.Index(fields=["employee", "starts_on"]), models.Index(fields=["status"])]

    def __str__(self) -> str:
        return self.number or f"{self.absence_type} {self.starts_on}"

    @property
    def is_active(self) -> bool:
        return self.status in (self.Status.SUBMITTED, self.Status.MANAGER_APPROVED, self.Status.APPROVED,
                               self.Status.CANCEL_REQUESTED)


class LeaveAttachment(OmniModel):
    """F12 / T12 — supporting document of a request; stored privately, served through a checked endpoint."""
    request = models.ForeignKey(LeaveRequest, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to="attendance/justifications/%Y/%m")
    name = models.CharField(_("file name"), max_length=255)
    content_type = models.CharField(max_length=100, blank=True)
    size = models.PositiveIntegerField(default=0)
    confidential = models.BooleanField(default=False)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self) -> str:
        return self.name


class ApprovalDelegation(OmniModel):
    """F13 — a manager hands their approvals to a delegate for a period."""
    delegator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    delegate = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    starts_on = models.DateField(_("from"))
    ends_on = models.DateField(_("until"))

    class Meta:
        ordering = ["-starts_on"]
