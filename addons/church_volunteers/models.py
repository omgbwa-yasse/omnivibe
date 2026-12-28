"""Volunteers add-on of Church (145), from ChurchWave (volunteers): ministry positions, who is qualified for
what, unavailability, the service rota per worship service, confirmations and swaps."""

from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, unique_code


class Position(VReference):
    """Usher, sound, worship leader, interpreter, Sunday school monitor, protocol…"""

    group = models.ForeignKey("omni_church.Group", null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                              verbose_name=_("ministry"))
    needed = models.PositiveIntegerField(_("people needed per service"), default=1)

    class Meta(VReference.Meta):
        constraints = [unique_code("volunteer_position")]


class Qualification(VModel):
    member = models.ForeignKey("omni_church.Member", on_delete=models.CASCADE, related_name="+")
    position = models.ForeignKey(Position, on_delete=models.CASCADE, related_name="volunteers")
    since = models.DateField(_("since"))

    class Meta:
        constraints = [models.UniqueConstraint(fields=["member", "position"], name="volunteer_qualified_once")]


class Unavailability(VModel):
    member = models.ForeignKey("omni_church.Member", on_delete=models.CASCADE, related_name="+")
    start = models.DateField(_("from"))
    end = models.DateField(_("until"))
    reason = models.CharField(_("reason"), max_length=150, blank=True)

    class Meta:
        ordering = ["start"]


class Assignment(VModel):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        CONFIRMED = "confirmed", _("Confirmed")
        DECLINED = "declined", _("Declined")
        DONE = "done", _("Served")
        ABSENT = "absent", _("Absent")

    FINAL = ("declined", "done", "absent")
    service = models.ForeignKey("omni_church.Service", on_delete=models.CASCADE, related_name="+")
    position = models.ForeignKey(Position, on_delete=models.PROTECT, related_name="+")
    member = models.ForeignKey("omni_church.Member", on_delete=models.PROTECT, related_name="+")
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PLANNED,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["service", "position"]


class Swap(VModel):
    class Status(models.TextChoices):
        ASKED = "asked", _("Asked")
        ACCEPTED = "accepted", _("Accepted")
        REFUSED = "refused", _("Refused")

    FINAL = ("accepted", "refused")
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="swaps")
    replacement = models.ForeignKey("omni_church.Member", on_delete=models.PROTECT, related_name="+")
    reason = models.CharField(_("reason"), max_length=200, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.ASKED, editable=False)
