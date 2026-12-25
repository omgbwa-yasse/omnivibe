"""Module 58 Salle de sport: access cards, access log (turnstile), coaches, group classes and bookings.
Rights come from 75 Abonnements (plan access tags) or 79 Adhésions (members in good standing)."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class AccessCard(SectorModel):
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    code = models.CharField(_("card / QR code"), max_length=60)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="gym_card_uniq")]


class AccessLog(SectorModel):
    card_code = models.CharField(_("card code"), max_length=60)
    contact = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")
    at = models.DateTimeField(_("at"))
    granted = models.BooleanField(_("granted"))
    reason = models.CharField(_("reason"), max_length=120, blank=True)


class Coach(SectorModel):
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    specialties = models.CharField(_("specialties"), max_length=200, blank=True)


class GymClass(SectorModel):
    name = models.CharField(_("name"), max_length=80, help_text="Zumba, Crossfit, Yoga…")
    coach = models.ForeignKey(Coach, on_delete=models.PROTECT, related_name="classes")
    start = models.DateTimeField(_("start"))
    duration_minutes = models.PositiveIntegerField(_("duration"), default=60)
    capacity = models.PositiveIntegerField(_("capacity"), default=20)
    room = models.CharField(_("room"), max_length=40, blank=True)
    cancelled = models.BooleanField(_("cancelled"), default=False)


class ClassBooking(SectorModel):
    gym_class = models.ForeignKey(GymClass, on_delete=models.CASCADE, related_name="bookings")
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    state = models.CharField(_("state"), max_length=10, default="booked",
                             choices=[("booked", _("Booked")), ("waiting", _("Waiting list")),
                                      ("cancelled", _("Cancelled")), ("attended", _("Attended"))])
