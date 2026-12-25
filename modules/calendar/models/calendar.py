"""Calendars, events, invitations and reminders (docs/06-classes.md)."""
from __future__ import annotations

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, OmniReferenceModel, Unit

hex_color = RegexValidator(r"^#[0-9a-fA-F]{6}$", _("Enter a colour such as #2563eb."))


class EventCategory(OmniReferenceModel):
    """Reference list 3.2 (labels per language, colour, counts as unavailable)."""
    color = models.CharField(_("colour"), max_length=7, default="#64748b", validators=[hex_color])
    counts_as_busy = models.BooleanField(_("counts as unavailable"), default=False)

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("event category")
        verbose_name_plural = _("event categories")

    def in_use(self) -> bool:
        return self.events.exists()


class Calendar(OmniModel):
    class Kind(models.TextChoices):
        PERSONAL = "personal", _("Personal")
        UNIT = "unit", _("Unit")
        ENTITY = "entity", _("Entity")

    class Visibility(models.TextChoices):
        MEMBERS = "members", _("Members of the unit")
        ENTITY = "entity", _("Whole entity")

    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, editable=False)
    owner_user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="+", editable=False)
    owner_unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                   editable=False)
    name = models.CharField(_("name"), max_length=120)
    color = models.CharField(_("colour"), max_length=7, default="#2563eb", validators=[hex_color])
    visibility = models.CharField(_("visibility"), max_length=10, choices=Visibility.choices,
                                  default=Visibility.ENTITY)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("calendar")
        ordering = ["kind", "name"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "owner_user"], condition=Q(kind="personal"),
                                    name="calendar_one_personal_per_user"),
            models.UniqueConstraint(fields=["entity"], condition=Q(kind="entity"), name="calendar_one_per_entity"),
            models.CheckConstraint(
                condition=(Q(kind="personal", owner_user__isnull=False, owner_unit__isnull=True)
                           | Q(kind="unit", owner_unit__isnull=False, owner_user__isnull=True)
                           | Q(kind="entity", owner_user__isnull=True, owner_unit__isnull=True)),
                name="calendar_owner_matches_kind"),
        ]

    def __str__(self) -> str:
        return self.name


class Event(OmniModel):
    class Status(models.TextChoices):
        TENTATIVE = "tentative", _("Tentative")
        CONFIRMED = "confirmed", _("Confirmed")
        CANCELLED = "cancelled", _("Cancelled")

    class Visibility(models.TextChoices):
        PUBLIC = "public", _("Public")
        PRIVATE = "private", _("Private")

    calendar = models.ForeignKey(Calendar, on_delete=models.PROTECT, related_name="events")
    title = models.CharField(_("title"), max_length=200)
    description = models.TextField(_("description"), max_length=5000, blank=True)
    location = models.CharField(_("location"), max_length=200, blank=True)
    category = models.ForeignKey(EventCategory, null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="events")
    start = models.DateTimeField(_("start"))
    end = models.DateTimeField(_("end"))
    all_day = models.BooleanField(_("all day"), default=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.CONFIRMED,
                              editable=False)
    visibility = models.CharField(_("visibility"), max_length=8, choices=Visibility.choices,
                                  default=Visibility.PUBLIC)
    organizer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
                                  editable=False)
    cancel_reason = models.CharField(_("cancellation reason"), max_length=500, blank=True, editable=False)
    cancelled_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("event")
        ordering = ["start", "end"]
        constraints = [models.CheckConstraint(condition=Q(end__gt=models.F("start")), name="event_end_after_start")]
        indexes = [models.Index(fields=["entity", "start"]), models.Index(fields=["calendar", "start"])]

    def __str__(self) -> str:
        return self.title


class EventParticipant(models.Model):
    class Response(models.TextChoices):
        INVITED = "invited", _("Invited")
        ACCEPTED = "accepted", _("Accepted")
        DECLINED = "declined", _("Declined")
        TENTATIVE = "tentative", _("Tentative")

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="participants")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                             related_name="calendar_invitations")
    external_name = models.CharField(_("name"), max_length=120, blank=True)
    external_email = models.EmailField(_("email"), blank=True)
    response = models.CharField(_("response"), max_length=10, choices=Response.choices, default=Response.INVITED)
    comment = models.CharField(_("comment"), max_length=500, blank=True)
    answered_at = models.DateTimeField(null=True, blank=True)
    anonymised_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["event", "user"], condition=Q(user__isnull=False),
                                    name="participant_once_per_event"),
            models.CheckConstraint(condition=Q(user__isnull=False) | ~Q(external_name=""),
                                   name="participant_internal_or_named"),
        ]
        indexes = [models.Index(fields=["user", "response"])]

    def __str__(self) -> str:
        return str(self.user or self.external_name)


class Reminder(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="reminders")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    minutes_before = models.PositiveIntegerField()
    acknowledged_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["event", "user", "minutes_before"], name="reminder_unique")]
        indexes = [models.Index(fields=["user", "acknowledged_at"])]

    def __str__(self) -> str:
        return f"{self.event_id} −{self.minutes_before} min"
