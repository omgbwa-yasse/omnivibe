"""Reference data of module 33 (docs/06-classes.md): schedules, holidays, absence types, accrual and overtime rules.

Delivered by `defaults.py` from the country pack, then owned by the client. A used row is archived, never deleted
(guards.py, pattern T6).
"""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel


class ReferenceModel(OmniModel):
    """Patterns T1/T11: code unique in the entity, system rows delivered by the pack."""
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    is_system = models.BooleanField(_("delivered by the pack"), default=False, editable=False)
    is_active = models.BooleanField(_("active"), default=True)
    order = models.PositiveSmallIntegerField(_("order"), default=0)

    class Meta:
        abstract = True
        ordering = ["order", "name"]

    def __str__(self) -> str:
        return self.name


def _unique_code(name: str) -> list[models.UniqueConstraint]:
    return [models.UniqueConstraint(fields=["entity", "code"], name=f"att_{name}_code_unique")]


class WorkSchedule(ReferenceModel):
    """SD01 — weekly or cyclic schedule; `flexible` = fixed core slots + weekly volume."""

    class Kind(models.TextChoices):
        FIXED = "fixed", _("Fixed")
        CYCLIC = "cyclic", _("Cyclic")
        FLEXIBLE = "flexible", _("Flexible")

    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.FIXED)
    cycle_weeks = models.PositiveSmallIntegerField(_("weeks in the cycle"), default=1)
    cycle_start = models.DateField(_("cycle reference date"), null=True, blank=True,
                                   help_text=_("Monday of the first week of the cycle."))
    flexible_weekly_minutes = models.PositiveIntegerField(_("weekly volume (minutes, flexible)"), null=True,
                                                          blank=True)
    late_tolerance = models.PositiveSmallIntegerField(_("late tolerance (minutes)"), null=True, blank=True,
                                                      help_text=_("Blank = module parameter P05."))
    is_default = models.BooleanField(_("default schedule of the entity"), default=False)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("work schedule")
        constraints = _unique_code("schedule")


class ScheduleDay(models.Model):
    """A day of one week of the cycle: worked (with its slots) or rest. RG02: at least one rest day per week."""

    schedule = models.ForeignKey(WorkSchedule, on_delete=models.CASCADE, related_name="days")
    week = models.PositiveSmallIntegerField(_("week of the cycle"), default=0)
    weekday = models.PositiveSmallIntegerField(_("weekday (0 = Monday)"))

    class Meta:
        ordering = ["week", "weekday"]
        constraints = [
            models.UniqueConstraint(fields=["schedule", "week", "weekday"], name="att_scheduleday_unique"),
            models.CheckConstraint(condition=models.Q(weekday__lte=6), name="att_scheduleday_weekday"),
        ]

    def __str__(self) -> str:
        return f"{self.schedule_id} W{self.week} D{self.weekday}"

    @property
    def is_rest(self) -> bool:
        return not self.schedule.slots.filter(week=self.week, weekday=self.weekday).exists()


class ScheduleSlot(models.Model):
    """A planned slot of one day of one week of the cycle. A day without slot is a rest day."""
    schedule = models.ForeignKey(WorkSchedule, on_delete=models.CASCADE, related_name="slots")
    week = models.PositiveSmallIntegerField(_("week of the cycle"), default=0)
    weekday = models.PositiveSmallIntegerField(_("weekday (0 = Monday)"))
    starts_at = models.TimeField(_("start"))
    ends_at = models.TimeField(_("end"), help_text=_("Before the start = ends the next day (night)."))
    break_minutes = models.PositiveSmallIntegerField(_("break (minutes)"), default=0)

    class Meta:
        ordering = ["week", "weekday", "starts_at"]
        constraints = [models.CheckConstraint(condition=models.Q(weekday__lte=6), name="att_slot_weekday")]

    def __str__(self) -> str:
        return f"W{self.week} D{self.weekday} {self.starts_at:%H:%M}-{self.ends_at:%H:%M}"

    @property
    def minutes(self) -> int:
        start = self.starts_at.hour * 60 + self.starts_at.minute
        end = self.ends_at.hour * 60 + self.ends_at.minute
        if end <= start:
            end += 24 * 60
        return max(0, end - start - self.break_minutes)


class HolidayCalendar(OmniModel):
    """SD02 — calendar of one year of the entity; holds its public holidays."""
    year = models.PositiveSmallIntegerField(_("year"))
    generated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-year"]
        verbose_name = _("holiday calendar")
        constraints = [models.UniqueConstraint(fields=["entity", "year"], name="att_calendar_unique")]

    def __str__(self) -> str:
        return str(self.year)


class Holiday(OmniModel):
    """SD02 — public holiday of the entity (the entity's calendar is the set of its rows)."""
    calendar = models.ForeignKey(HolidayCalendar, null=True, blank=True, on_delete=models.CASCADE,
                                 related_name="holidays")
    date = models.DateField(_("date"))
    name = models.CharField(_("name"), max_length=150)
    paid = models.BooleanField(_("paid"), default=True)
    half_day = models.BooleanField(_("half day (afternoon)"), default=False)
    from_pack = models.BooleanField(default=False, editable=False)

    class Meta:
        ordering = ["date"]
        verbose_name = _("public holiday")
        constraints = [models.UniqueConstraint(fields=["entity", "date"], name="att_holiday_unique")]

    def __str__(self) -> str:
        return f"{self.date} {self.name}"


class AbsenceType(ReferenceModel):
    """SD05 — type that carries the behaviour of an absence (pattern T1)."""

    class Unit(models.TextChoices):
        DAY = "day", _("Day")
        HALF_DAY = "half_day", _("Half day")
        HOUR = "hour", _("Hour")

    color = models.CharField(_("colour"), max_length=7, default="#2563eb")
    unit = models.CharField(_("unit"), max_length=10, choices=Unit.choices, default=Unit.DAY)
    paid = models.BooleanField(_("paid"), default=True)
    deducts_balance = models.BooleanField(_("deducted from a balance"), default=False)
    requires_attachment = models.BooleanField(_("supporting document required"), default=False)
    attachment_days = models.PositiveSmallIntegerField(_("document due within (days)"), default=0)
    notice_days = models.PositiveSmallIntegerField(_("notice (days)"), default=0)
    max_per_request = models.PositiveSmallIntegerField(_("maximum per request (days)"), null=True, blank=True)
    annual_cap = models.PositiveSmallIntegerField(_("maximum per year (days)"), null=True, blank=True)
    sex = models.CharField(_("reserved to sex"), max_length=1, blank=True, help_text=_("ISO 5218: 1 man, 2 woman."))
    confidential = models.BooleanField(_("confidential reason"), default=False)
    counts_as_service = models.BooleanField(_("counts as service for accrual"), default=True)
    calendar_days = models.BooleanField(_("counted in calendar days"), default=False)
    requires_hr_approval = models.BooleanField(_("HR approval"), default=False)
    protected = models.BooleanField(_("protected (suspension of the contract)"), default=False)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("absence type")
        constraints = _unique_code("absencetype")


class AccrualRule(OmniModel):
    """SD05 — days earned per month of service for a balance type, with optional conditions and bonus."""
    absence_type = models.ForeignKey(AbsenceType, on_delete=models.PROTECT, related_name="accrual_rules")
    code = models.CharField(_("code"), max_length=30, blank=True)
    name = models.CharField(_("name"), max_length=150, blank=True)
    days_per_month = models.DecimalField(_("days per month"), max_digits=5, decimal_places=2, default=0)
    contract_kind = models.CharField(_("contract kind"), max_length=16, blank=True)
    min_seniority_months = models.PositiveSmallIntegerField(_("minimum seniority (months)"), default=0)
    bonus_days = models.DecimalField(_("bonus days"), max_digits=5, decimal_places=2, default=0)
    bonus_every_years = models.PositiveSmallIntegerField(_("bonus per … years of seniority"), default=0,
                                                         help_text=_("0 = bonus per child (with minimum children)."))
    min_children = models.PositiveSmallIntegerField(_("minimum children in charge"), default=0)
    sex = models.CharField(_("sex"), max_length=1, blank=True)
    max_age = models.PositiveSmallIntegerField(_("maximum age"), null=True, blank=True)
    annual_cap = models.DecimalField(_("annual cap (days)"), max_digits=5, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(_("active"), default=True)
    is_system = models.BooleanField(default=False, editable=False)

    class Meta:
        verbose_name = _("accrual rule")
        ordering = ["absence_type", "pk"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], condition=~models.Q(code=""),
                                               name="att_accrualrule_code_unique")]

    def __str__(self) -> str:
        return self.name or f"{self.absence_type} {self.days_per_month}"


class OvertimeRule(ReferenceModel):
    """SD07 — overtime category (the amount is computed by 32 Paie)."""

    class Kind(models.TextChoices):
        DAY = "day", _("Weekly band")
        NIGHT = "night", _("Night")
        SUNDAY = "sunday", _("Sunday")
        HOLIDAY = "holiday", _("Public holiday")

    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.DAY)
    from_weekly_hours = models.PositiveSmallIntegerField(_("from the … hour of the week"), null=True, blank=True)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("overtime rule")
        constraints = _unique_code("overtime")
