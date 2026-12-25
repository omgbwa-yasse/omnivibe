"""Module 111 Cinéma / salle de spectacle: halls with seat maps, shows (films, plays, concerts), screenings,
seat sales (tickets) and concessions through 20 Point de vente."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class Hall(SectorModel):
    name = models.CharField(_("name"), max_length=60)
    rows = models.PositiveIntegerField(_("rows"))
    seats_per_row = models.PositiveIntegerField(_("seats per row"))
    disabled_seats = models.JSONField(_("unusable seats"), default=list, blank=True, help_text='["A1", "C7"]')
    premium_rows = models.JSONField(_("premium rows"), default=list, blank=True, help_text='["H", "J"]')


class Show(SectorModel):
    title = models.CharField(_("title"), max_length=200)
    kind = models.CharField(_("kind"), max_length=10, default="film",
                            choices=[("film", _("Film")), ("play", _("Play")), ("concert", _("Concert"))])
    duration_minutes = models.PositiveIntegerField(_("duration"))
    rating = models.CharField(_("age rating"), max_length=10, blank=True)


class Screening(SectorModel):
    show = models.ForeignKey(Show, on_delete=models.PROTECT, related_name="screenings")
    hall = models.ForeignKey(Hall, on_delete=models.PROTECT, related_name="screenings")
    start = models.DateTimeField(_("start"))
    end = models.DateTimeField(_("end"), editable=False)
    price = money(_("standard price"))
    premium_price = money(_("premium price"))
    language = models.CharField(_("version"), max_length=10, blank=True)
    cancelled = models.BooleanField(_("cancelled"), default=False)


class SeatTicket(SectorModel):
    screening = models.ForeignKey(Screening, on_delete=models.PROTECT, related_name="seats")
    seat = models.CharField(_("seat"), max_length=6)
    price = money(_("price"))
    customer = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="+")
    pos_order = models.ForeignKey("omni_pos.PosOrder", null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="+")
    state = models.CharField(_("state"), max_length=10, default="sold",
                             choices=[("sold", _("Sold")), ("refunded", _("Refunded"))])

    class Meta:
        constraints = [models.UniqueConstraint(fields=["screening", "seat"], condition=models.Q(state="sold"),
                                               name="cinema_seat_once")]
