"""Models of module 78 Planning d'équipes (docs/06-classes.md).

SD01 references (ShiftType, WorkPost, Team, TeamMember), SD02 cycles and needs (RotationCycle, CycleDay,
Requirement), SD03 rosters (Roster, Shift, ShiftChange), SD05 swaps (SwapRequest).
"""
from __future__ import annotations

import datetime as dt

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, Unit


class ReferenceModel(OmniModel):
    """Patterns T1/T11: code unique in the entity, system rows delivered by the pack."""
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    is_system = models.BooleanField(_("delivered by the pack"), default=False, editable=False)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        abstract = True
        ordering = ["code"]

    def __str__(self) -> str:
        return self.name


def _code_unique(name: str) -> list[models.UniqueConstraint]:
    return [models.UniqueConstraint(fields=["entity", "code"], name=f"shf_{name}_code_unique")]


def minutes_between(start: dt.time, end: dt.time) -> int:
    """RG02 — an end before the start ends the next day."""
    a, b = start.hour * 60 + start.minute, end.hour * 60 + end.minute
    return b - a if b > a else b + 1440 - a


class ShiftType(ReferenceModel):
    """F01 — shift template."""

    class Kind(models.TextChoices):
        WORK = "work", _("Work")
        ON_CALL = "on_call", _("On call")

    starts_at = models.TimeField(_("start"))
    ends_at = models.TimeField(_("end"))
    break_minutes = models.PositiveSmallIntegerField(_("break (minutes)"), default=0)
    color = models.CharField(_("colour"), max_length=7, default="#2563eb")
    kind = models.CharField(_("kind"), max_length=8, choices=Kind.choices, default=Kind.WORK)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("shift type")
        constraints = _code_unique("type")

    @property
    def minutes(self) -> int:
        return max(0, minutes_between(self.starts_at, self.ends_at) - self.break_minutes)


class WorkPost(ReferenceModel):
    """F02 — a post to hold in a unit; `qualification` is checked only when module 129 is installed (RG11)."""
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="shift_posts", verbose_name=_("unit"))
    qualification = models.CharField(_("required qualification"), max_length=60, blank=True)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("work post")
        constraints = _code_unique("post")


class Team(ReferenceModel):
    """F02 — employees planned together (one unit)."""
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="shift_teams", verbose_name=_("unit"))

    class Meta(ReferenceModel.Meta):
        verbose_name = _("team")
        constraints = _code_unique("team")


class TeamMember(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="members")
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="shift_teams")
    cycle_offset = models.PositiveSmallIntegerField(_("offset in the cycle (days)"), default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["team", "employee"], name="shf_member_unique")]

    def __str__(self) -> str:
        return f"{self.team_id}/{self.employee_id}"


class RotationCycle(ReferenceModel):
    """F03 — sequence of days repeated from `starts_on`; a day without shift type is a rest day."""
    starts_on = models.DateField(_("first day of the cycle"))

    class Meta(ReferenceModel.Meta):
        verbose_name = _("rotation cycle")
        constraints = _code_unique("cycle")

    @property
    def length(self) -> int:
        return self.days.count()


class CycleDay(models.Model):
    cycle = models.ForeignKey(RotationCycle, on_delete=models.CASCADE, related_name="days")
    index = models.PositiveSmallIntegerField(_("day of the cycle (0 = first)"))
    shift_type = models.ForeignKey(ShiftType, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="cycle_days")

    class Meta:
        ordering = ["index"]
        constraints = [models.UniqueConstraint(fields=["cycle", "index"], name="shf_cycleday_unique")]

    def __str__(self) -> str:
        return f"{self.cycle_id}#{self.index}"


class Requirement(OmniModel):
    """F04 — people expected for a post and a shift type on a weekday (0 = Monday)."""
    post = models.ForeignKey(WorkPost, on_delete=models.CASCADE, related_name="requirements")
    shift_type = models.ForeignKey(ShiftType, on_delete=models.PROTECT, related_name="requirements")
    weekday = models.PositiveSmallIntegerField(_("weekday (0 = Monday)"))
    headcount = models.PositiveSmallIntegerField(_("headcount"), default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["post", "shift_type", "weekday"], name="shf_requirement_unique"),
            models.CheckConstraint(condition=Q(weekday__lte=6), name="shf_requirement_weekday"),
        ]

    def __str__(self) -> str:
        return f"{self.post_id} {self.weekday}"


class Roster(OmniModel):
    """F05/F10 — schedule of a unit over a date range: draft → published → locked."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PUBLISHED = "published", _("Published")
        LOCKED = "locked", _("Locked")

    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="rosters", verbose_name=_("unit"))
    name = models.CharField(_("name"), max_length=150, blank=True)
    starts_on = models.DateField(_("from"))
    ends_on = models.DateField(_("until"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True)
    published_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name="+")
    locked_at = models.DateTimeField(null=True, blank=True)
    reopen_reason = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-starts_on"]
        constraints = [models.CheckConstraint(condition=Q(ends_on__gte=models.F("starts_on")),
                                              name="shf_roster_dates")]
        indexes = [models.Index(fields=["entity", "unit", "starts_on"])]

    def __str__(self) -> str:
        return self.name or f"{self.starts_on} → {self.ends_on}"


class Shift(OmniModel):
    """F06 — one employee on one slot of one day (RG02: the day of its start)."""

    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        CANCELLED = "cancelled", _("Cancelled")

    roster = models.ForeignKey(Roster, on_delete=models.CASCADE, related_name="shifts")
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.PROTECT, related_name="shifts")
    date = models.DateField(_("date"))
    shift_type = models.ForeignKey(ShiftType, null=True, blank=True, on_delete=models.PROTECT, related_name="shifts")
    post = models.ForeignKey(WorkPost, null=True, blank=True, on_delete=models.PROTECT, related_name="shifts")
    starts_at = models.DateTimeField(_("start"))
    ends_at = models.DateTimeField(_("end"))
    break_minutes = models.PositiveSmallIntegerField(_("break (minutes)"), default=0)
    kind = models.CharField(_("kind"), max_length=8, choices=ShiftType.Kind.choices, default=ShiftType.Kind.WORK)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PLANNED)
    note = models.CharField(_("note"), max_length=300, blank=True)

    class Meta:
        ordering = ["date", "starts_at"]
        constraints = [models.CheckConstraint(condition=Q(ends_at__gt=models.F("starts_at")), name="shf_shift_times")]
        indexes = [models.Index(fields=["employee", "date"]), models.Index(fields=["roster", "date"])]

    def __str__(self) -> str:
        return f"{self.employee_id} {self.date}"

    @property
    def minutes(self) -> int:
        return max(0, int((self.ends_at - self.starts_at).total_seconds() // 60) - self.break_minutes)


class ShiftChange(OmniModel):
    """S15 — trace of a change made to a published shift (T4)."""
    shift = models.ForeignKey(Shift, on_delete=models.CASCADE, related_name="changes")
    kind = models.CharField(max_length=20)
    before = models.JSONField(default=dict)
    after = models.JSONField(default=dict)
    reason = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.shift_id} {self.kind}"


class SwapRequest(OmniModel):
    """F11 — give a shift to a colleague, or exchange it against one of theirs: colleague, then manager."""

    class Status(models.TextChoices):
        REQUESTED = "requested", _("Waiting for the colleague")
        ACCEPTED = "accepted", _("Waiting for approval")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")
        CANCELLED = "cancelled", _("Cancelled")

    shift = models.ForeignKey(Shift, on_delete=models.CASCADE, related_name="swap_requests")
    requester = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="+")
    colleague = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="+")
    their_shift = models.ForeignKey(Shift, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.REQUESTED)
    note = models.CharField(_("note"), max_length=300, blank=True)
    answered_at = models.DateTimeField(null=True, blank=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")
    decision_note = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.shift_id} → {self.colleague_id}"
