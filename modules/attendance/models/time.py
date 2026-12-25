"""Time of module 33: schedule assignments, punches, computed days, anomalies, corrections, overtime."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel

from .reference import AbsenceType, OvertimeRule, WorkSchedule


class ScheduleAssignment(OmniModel):
    """F01.1 — schedule of an employee from a date (RG03: no overlap)."""
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="schedule_assignments")
    schedule = models.ForeignKey(WorkSchedule, on_delete=models.PROTECT, related_name="assignments")
    starts_on = models.DateField(_("from"))
    ends_on = models.DateField(_("until"), null=True, blank=True)

    class Meta:
        ordering = ["-starts_on"]
        indexes = [models.Index(fields=["employee", "starts_on"])]


class Punch(OmniModel):
    """F03 — clock in / out. Never deleted: a wrong punch is cancelled with a reason (RG10)."""

    class Direction(models.TextChoices):
        IN = "in", _("In")
        OUT = "out", _("Out")

    class Source(models.TextChoices):
        WEB = "web", _("Web")
        MANUAL = "manual", _("Manual entry")
        IMPORT = "import", _("Import")
        DEVICE = "device", _("Device")

    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="punches")
    at = models.DateTimeField(_("time"))
    day = models.DateField(_("attendance day"))
    direction = models.CharField(_("direction"), max_length=3, choices=Direction.choices)
    source = models.CharField(_("source"), max_length=10, choices=Source.choices, default=Source.WEB)
    note = models.CharField(_("reason"), max_length=255, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["at"]
        indexes = [models.Index(fields=["employee", "day"])]


class AttendanceDay(OmniModel):
    """F04 — result of the computation of one day (recomputed until the period is closed)."""

    class Status(models.TextChoices):
        PRESENT = "present", _("Present")
        ABSENT_JUSTIFIED = "justified", _("Justified absence")
        ABSENT = "absent", _("Unjustified absence")
        REST = "rest", _("Rest day")
        HOLIDAY = "holiday", _("Public holiday")
        INCOMPLETE = "incomplete", _("Incomplete punches")
        SUSPENDED = "suspended", _("Contract suspended")
        FUTURE = "future", _("Not yet worked")

    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="attendance_days")
    date = models.DateField(_("date"))
    status = models.CharField(_("status"), max_length=12, choices=Status.choices)
    planned_minutes = models.PositiveIntegerField(default=0)
    worked_minutes = models.PositiveIntegerField(default=0)
    absence_minutes = models.PositiveIntegerField(default=0)
    late_minutes = models.PositiveIntegerField(default=0)
    early_minutes = models.PositiveIntegerField(default=0)
    overtime_minutes = models.PositiveIntegerField(default=0)
    night_minutes = models.PositiveIntegerField(default=0)
    absence_type = models.ForeignKey(AbsenceType, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    is_holiday = models.BooleanField(default=False)
    is_sunday = models.BooleanField(default=False)
    late_accepted = models.BooleanField(default=False)

    class Meta:
        ordering = ["date"]
        constraints = [models.UniqueConstraint(fields=["employee", "date"], name="att_day_unique")]


class Anomaly(OmniModel):
    """F05 — gap to settle before closing the period."""

    class Kind(models.TextChoices):
        MISSING_PUNCH = "missing_punch", _("Missing punch")
        LATE = "late", _("Late arrival")
        EARLY = "early", _("Early departure")
        ABSENT = "absent", _("Unjustified absence")
        NO_REST = "no_rest", _("Weekly rest not respected")

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        RESOLVED = "resolved", _("Resolved")
        DISMISSED = "dismissed", _("Dismissed")

    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="attendance_anomalies")
    date = models.DateField(_("date"))
    kind = models.CharField(_("kind"), max_length=16, choices=Kind.choices)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN)
    minutes = models.PositiveIntegerField(default=0)
    resolution = models.CharField(_("resolution"), max_length=255, blank=True)
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="+")
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["date"]
        constraints = [models.UniqueConstraint(fields=["employee", "date", "kind"], name="att_anomaly_unique")]


class Correction(OmniModel):
    """RG17 — trace of every correction: before, after, reason, author (pattern T4)."""
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="attendance_corrections")
    date = models.DateField(_("date"))
    kind = models.CharField(_("kind"), max_length=30)
    before = models.JSONField(default=dict)
    after = models.JSONField(default=dict)
    reason = models.CharField(_("reason"), max_length=255)

    class Meta:
        ordering = ["-created_at"]


class OvertimeEntry(OmniModel):
    """F14 — overtime of one day in one category, approved before reaching the payroll (RG29)."""

    class Status(models.TextChoices):
        PROPOSED = "proposed", _("To approve")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")
        BANKED = "banked", _("Banked as time off")

    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="overtime_entries")
    date = models.DateField(_("date"))
    rule = models.ForeignKey(OvertimeRule, on_delete=models.PROTECT, related_name="entries")
    minutes = models.PositiveIntegerField(_("minutes"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PROPOSED)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")
    decided_at = models.DateTimeField(null=True, blank=True)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["date"]
        constraints = [models.UniqueConstraint(fields=["employee", "date", "rule"], name="att_overtime_unique")]
