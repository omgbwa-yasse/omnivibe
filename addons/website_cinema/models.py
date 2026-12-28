"""Online seat booking: the seats are SeatTickets of module Cinéma (state « sold », no till order) held for the
booking; paid → kept and counted, payment overdue or cancelled → refunded, so the seats are free again."""

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class WebSeatBooking(SectorModel):
    class State(models.TextChoices):
        PENDING = "pending", _("Awaiting payment")
        PAID = "paid", _("Paid")
        RELEASED = "released", _("Released")

    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    site = models.ForeignKey("omni_website.Site", on_delete=models.PROTECT, related_name="+", verbose_name=_("site"))
    screening = models.ForeignKey("omni_cinema.Screening", on_delete=models.PROTECT, related_name="+")
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    seats = models.JSONField(_("seats"), default=list)
    tickets = models.ManyToManyField("omni_cinema.SeatTicket", related_name="+", blank=True)
    total = money(_("total"))
    expires_at = models.DateTimeField(_("pay before"), null=True, blank=True)
    paid_at = models.DateTimeField(_("paid at"), null=True, blank=True)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.PENDING)

    class Meta:
        verbose_name = _("online seat booking")
        ordering = ["-id"]

    def __str__(self):
        return self.number or f"#{self.pk}"
