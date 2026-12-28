"""Module 46 Hôtel: room types and rates, rooms with housekeeping status, reservations, stays (folio
charges), check-in / check-out, housekeeping tasks."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class RoomType(SectorModel):
    code = models.SlugField(_("code"), max_length=20)
    name = models.CharField(_("name"), max_length=80)
    capacity = models.PositiveIntegerField(_("max guests"), default=2)
    nightly_rate = money(_("nightly rate"))


class Room(SectorModel):
    number = models.CharField(_("number"), max_length=10)
    room_type = models.ForeignKey(RoomType, on_delete=models.PROTECT, related_name="rooms")
    floor = models.CharField(_("floor"), max_length=10, blank=True)
    housekeeping = models.CharField(_("housekeeping"), max_length=12, default="clean",
                                    choices=[("clean", _("Clean")), ("dirty", _("Dirty")),
                                             ("maintenance", _("Out of order"))])
    occupied = models.BooleanField(_("occupied"), default=False, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "number"], name="hotel_room_uniq")]


class Reservation(SectorModel):
    class State(models.TextChoices):
        CONFIRMED = "confirmed", _("Confirmed")
        CHECKED_IN = "checked_in", _("In house")
        CHECKED_OUT = "checked_out", _("Departed")
        CANCELLED = "cancelled", _("Cancelled")
        NO_SHOW = "no_show", _("No show")

    number = models.CharField(_("number"), max_length=40, blank=True)
    guest = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    room_type = models.ForeignKey(RoomType, on_delete=models.PROTECT, related_name="reservations")
    room = models.ForeignKey(Room, null=True, blank=True, on_delete=models.PROTECT, related_name="reservations")
    arrival = models.DateField(_("arrival"))
    departure = models.DateField(_("departure"))
    adults = models.PositiveIntegerField(_("adults"), default=1)
    children = models.PositiveIntegerField(_("children"), default=0)
    rate = money(_("nightly rate"))
    channel = models.CharField(_("channel"), max_length=20, default="direct",
                               choices=[("direct", _("Direct")), ("phone", _("Phone")), ("ota", _("Online agency")),
                                        ("company", _("Company")), ("website", _("Website"))])
    state = models.CharField(_("state"), max_length=12, choices=State.choices, default=State.CONFIRMED)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")
    LOCKED = ("room",)


class FolioCharge(SectorModel):
    reservation = models.ForeignKey(Reservation, on_delete=models.CASCADE, related_name="charges")
    date = models.DateField(_("date"))
    label = models.CharField(_("label"), max_length=120, help_text="Restaurant, minibar, blanchisserie…")
    amount = money(_("amount"))


class HousekeepingTask(SectorModel):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="tasks")
    date = models.DateField(_("date"))
    kind = models.CharField(_("kind"), max_length=12, default="departure",
                            choices=[("departure", _("Departure clean")), ("stayover", _("Stay-over")),
                                     ("maintenance", _("Maintenance"))])
    done = models.BooleanField(_("done"), default=False)
