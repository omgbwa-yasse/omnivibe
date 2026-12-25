"""Module 112 Parc de loisirs: ticket types (day, child, family), dated tickets with codes, attractions with
capacity per cycle and height limit, virtual queues by time slot, annual passes (75 Abonnements)."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class ParkTicketType(SectorModel):
    name = models.CharField(_("name"), max_length=60)
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    entries = models.PositiveIntegerField(_("entries allowed"), default=1)


class ParkTicket(SectorModel):
    ticket_type = models.ForeignKey(ParkTicketType, on_delete=models.PROTECT, related_name="tickets")
    code = models.CharField(_("code"), max_length=32, unique=True, editable=False)
    valid_on = models.DateField(_("valid on"))
    entries_used = models.PositiveIntegerField(_("entries used"), default=0, editable=False)
    pos_order = models.ForeignKey("omni_pos.PosOrder", null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="+")


class Attraction(SectorModel):
    name = models.CharField(_("name"), max_length=80)
    capacity_per_cycle = models.PositiveIntegerField(_("riders per cycle"))
    cycle_minutes = models.PositiveIntegerField(_("cycle (min)"))
    min_height_cm = models.PositiveIntegerField(_("minimum height (cm)"), default=0)
    is_open = models.BooleanField(_("open"), default=True)


class QueueEntry(SectorModel):
    attraction = models.ForeignKey(Attraction, on_delete=models.CASCADE, related_name="queue")
    ticket_code = models.CharField(_("ticket or pass code"), max_length=60)
    party_size = models.PositiveIntegerField(_("party size"), default=1)
    slot = models.DateTimeField(_("time slot"))
    state = models.CharField(_("state"), max_length=10, default="waiting",
                             choices=[("waiting", _("Waiting")), ("called", _("Called")), ("boarded", _("Boarded")),
                                      ("expired", _("Expired"))])


class EntryLog(SectorModel):
    code = models.CharField(_("code"), max_length=60)
    at = models.DateTimeField(_("at"))
    granted = models.BooleanField(_("granted"))
    reason = models.CharField(_("reason"), max_length=120, blank=True)
