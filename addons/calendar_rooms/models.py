"""Rooms and equipment booked from the calendar."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Resource(SectorModel):
    class Kind(models.TextChoices):
        ROOM = "room", _("Room")
        EQUIPMENT = "equipment", _("Equipment")
        VEHICLE = "vehicle", _("Vehicle")

    name = models.CharField(_("name"), max_length=120)
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.ROOM)
    location = models.CharField(_("location"), max_length=200, blank=True)
    capacity = models.PositiveSmallIntegerField(_("capacity (people)"), default=0)
    features = models.CharField(_("features"), max_length=300, blank=True, help_text="vidéoprojecteur, visio, tableau…")
    needs_approval = models.BooleanField(_("needs approval"), default=False)
    approver = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="+", verbose_name=_("approver"))
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["kind", "name"]


class Booking(SectorModel):
    class State(models.TextChoices):
        REQUESTED = "requested", _("Awaiting approval")
        CONFIRMED = "confirmed", _("Confirmed")
        REFUSED = "refused", _("Refused")
        CANCELLED = "cancelled", _("Cancelled")

    resource = models.ForeignKey(Resource, on_delete=models.PROTECT, related_name="bookings",
                                 verbose_name=_("room or equipment"))
    event = models.ForeignKey("omni_calendar.Event", on_delete=models.CASCADE, related_name="+",
                              verbose_name=_("event"))
    start = models.DateTimeField(_("start"), editable=False)
    end = models.DateTimeField(_("end"), editable=False)
    attendees = models.PositiveSmallIntegerField(_("attendees"), default=0)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.CONFIRMED,
                             editable=False)
    refusal_reason = models.CharField(_("reason"), max_length=300, blank=True, editable=False)

    class Meta:
        ordering = ["start"]
