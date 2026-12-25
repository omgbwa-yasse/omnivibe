"""Periods of module 33: monthly period (locked when closed), timesheets, regularizations, sent alerts."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel


class AttendancePeriod(OmniModel):
    """F17 — once closed, nothing of the period changes (RG26): corrections become regularizations."""

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        CLOSED = "closed", _("Closed")

    starts_on = models.DateField(_("from"))
    ends_on = models.DateField(_("until"))
    status = models.CharField(_("status"), max_length=6, choices=Status.choices, default=Status.OPEN)
    closed_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                  related_name="+")
    reopen_reason = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-starts_on"]
        constraints = [models.UniqueConstraint(fields=["entity", "starts_on"], name="att_period_unique")]

    def __str__(self) -> str:
        return f"{self.starts_on:%Y-%m}"


class Timesheet(OmniModel):
    """F16 — monthly summary of an employee, validated by the employee (optional) then the manager."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("To validate")
        EMPLOYEE_OK = "employee_ok", _("Validated by the employee")
        VALIDATED = "validated", _("Validated")

    period = models.ForeignKey(AttendancePeriod, on_delete=models.CASCADE, related_name="timesheets")
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="timesheets")
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.DRAFT)
    totals = models.JSONField(default=dict)
    employee_at = models.DateTimeField(null=True, blank=True)
    validated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name="+")
    validated_at = models.DateTimeField(null=True, blank=True)
    forced_reason = models.CharField(max_length=255, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["period", "employee"], name="att_timesheet_unique")]


class Regularization(OmniModel):
    """RG26 — correction of a closed day, carried by the next open period."""
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="regularizations")
    period = models.ForeignKey(AttendancePeriod, on_delete=models.PROTECT, related_name="regularizations")
    about_date = models.DateField(_("day concerned"))
    kind = models.CharField(_("kind"), max_length=30)
    minutes = models.IntegerField(_("minutes (+/-)"), default=0)
    days = models.DecimalField(_("days (+/-)"), max_digits=6, decimal_places=2, default=0)
    reason = models.CharField(_("reason"), max_length=255)


class AlertSent(OmniModel):
    """Idempotency of scheduled alerts (one row per alert, object and key)."""
    kind = models.CharField(max_length=30)
    object_id = models.CharField(max_length=64)
    key = models.CharField(max_length=40)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["kind", "object_id", "key"], name="att_alert_unique")]
