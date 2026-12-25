"""Module 113 Pressing / blanchisserie: service price list (per item type), deposits with tagged items,
item tracking through the workshop, pickup and claims."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class LaundryService(SectorModel):
    item_type = models.CharField(_("item"), max_length=60, help_text="Chemise, costume, robe, couette…")
    treatment = models.CharField(_("treatment"), max_length=20, default="wash_iron",
                                 choices=[("wash_iron", _("Wash & iron")), ("dry_clean", _("Dry cleaning")),
                                          ("iron", _("Ironing only")), ("dye", _("Dyeing"))])
    price = money(_("price"))
    express_price = money(_("express price"))
    turnaround_hours = models.PositiveIntegerField(_("turnaround (hours)"), default=48)


class Deposit(SectorModel):
    class State(models.TextChoices):
        RECEIVED = "received", _("Received")
        READY = "ready", _("Ready")
        PICKED_UP = "picked_up", _("Picked up")
        ABANDONED = "abandoned", _("Abandoned")

    number = models.CharField(_("number"), max_length=40, blank=True)
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    received_at = models.DateTimeField(_("received at"))
    promised_at = models.DateTimeField(_("promised for"))
    express = models.BooleanField(_("express"), default=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.RECEIVED)
    total = money(_("total"), editable=False)
    advance = money(_("advance paid"))
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")


class DepositItem(SectorModel):
    deposit = models.ForeignKey(Deposit, on_delete=models.CASCADE, related_name="items")
    service = models.ForeignKey(LaundryService, on_delete=models.PROTECT, related_name="+")
    tag = models.CharField(_("tag"), max_length=30, editable=False)
    description = models.CharField(_("description"), max_length=200, blank=True, help_text="Couleur, marque…")
    defects = models.CharField(_("defects noted at reception"), max_length=200, blank=True)
    price = money(_("price"), editable=False)
    stage = models.CharField(_("stage"), max_length=10, default="received",
                             choices=[("received", _("Received")), ("washing", _("Washing")),
                                      ("ironing", _("Ironing")), ("done", _("Done"))])

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "tag"], name="laundry_tag_uniq")]


class Claim(SectorModel):
    item = models.ForeignKey(DepositItem, on_delete=models.PROTECT, related_name="claims")
    description = models.TextField(_("description"))
    compensation = money(_("compensation"))
    state = models.CharField(_("state"), max_length=10, default="open",
                             choices=[("open", _("Open")), ("accepted", _("Accepted")), ("refused", _("Refused"))])
