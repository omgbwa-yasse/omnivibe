"""Module 53 Centre de formation: training catalogue, trainers, sessions, registrations with waiting list,
attendance per day, assessment and certificates."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class TrainingProgram(SectorModel):
    code = models.SlugField(_("code"), max_length=30)
    title = models.CharField(_("title"), max_length=200)
    objectives = models.TextField(_("objectives"), blank=True)
    duration_hours = models.PositiveIntegerField(_("duration (hours)"), default=7)
    price = money(_("price per trainee"))
    passing_score = models.DecimalField(_("passing score /20"), max_digits=4, decimal_places=2, null=True,
                                        blank=True, help_text=_("Empty = attendance-only certificate"))


class Trainer(SectorModel):
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    specialties = models.CharField(_("specialties"), max_length=255, blank=True)
    daily_rate = money(_("daily rate"))
    programs = models.ManyToManyField(TrainingProgram, blank=True, related_name="trainers")


class TrainingSession(SectorModel):
    class State(models.TextChoices):
        PLANNED = "planned", _("Planned")
        OPEN = "open", _("Open for registration")
        RUNNING = "running", _("Running")
        CLOSED = "closed", _("Closed")
        CANCELLED = "cancelled", _("Cancelled")

    program = models.ForeignKey(TrainingProgram, on_delete=models.PROTECT, related_name="sessions")
    trainer = models.ForeignKey(Trainer, null=True, blank=True, on_delete=models.PROTECT, related_name="sessions")
    start_date = models.DateField(_("start"))
    end_date = models.DateField(_("end"))
    location = models.CharField(_("location"), max_length=200, blank=True)
    capacity = models.PositiveIntegerField(_("capacity"), default=15)
    min_participants = models.PositiveIntegerField(_("minimum participants"), default=1)
    price = money(_("price"), null=True, blank=True, default=None, help_text=_("Empty = program price"))
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.PLANNED)


class Registration(SectorModel):
    class State(models.TextChoices):
        WAITING = "waiting", _("Waiting list")
        CONFIRMED = "confirmed", _("Confirmed")
        CANCELLED = "cancelled", _("Cancelled")
        COMPLETED = "completed", _("Completed")
        FAILED = "failed", _("Not certified")

    session = models.ForeignKey(TrainingSession, on_delete=models.PROTECT, related_name="registrations")
    trainee = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    payer = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                              related_name="+", help_text=_("Employer or funding body"))
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.WAITING)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")
    score = models.DecimalField(_("assessment /20"), max_digits=4, decimal_places=2, null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["session", "trainee"], name="training_reg_uniq")]


class AttendanceRecord(SectorModel):
    registration = models.ForeignKey(Registration, on_delete=models.CASCADE, related_name="attendance")
    date = models.DateField(_("date"))
    present = models.BooleanField(_("present"), default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["registration", "date"], name="training_att_uniq")]


class Certificate(SectorModel):
    registration = models.OneToOneField(Registration, on_delete=models.PROTECT, related_name="certificate")
    number = models.CharField(_("number"), max_length=40, blank=True)
    issued_on = models.DateField(_("issued on"))
    attendance_percent = models.PositiveIntegerField(_("attendance %"))
    hours = models.PositiveIntegerField(_("hours"))
