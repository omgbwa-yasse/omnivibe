"""Module 115 Atelier de réparation (phones, electronics, appliances): repair tickets, diagnosis and quote,
customer approval, parts used from stock (19), labour, delivery and repair warranty."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money, qty


class RepairTicket(SectorModel):
    class State(models.TextChoices):
        RECEIVED = "received", _("Received")
        DIAGNOSED = "diagnosed", _("Diagnosed — awaiting approval")
        APPROVED = "approved", _("Approved — in repair")
        REFUSED = "refused", _("Quote refused")
        REPAIRED = "repaired", _("Repaired — ready")
        UNREPAIRABLE = "unrepairable", _("Unrepairable")
        DELIVERED = "delivered", _("Delivered")

    number = models.CharField(_("number"), max_length=40, blank=True)
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    device_type = models.CharField(_("device"), max_length=20,
                                   choices=[("phone", _("Phone")), ("computer", _("Computer")), ("tv", _("TV")),
                                            ("appliance", _("Household appliance")), ("other", _("Other"))])
    brand = models.CharField(_("brand"), max_length=40)
    model = models.CharField(_("model"), max_length=60, blank=True)
    serial_number = models.CharField(_("serial / IMEI"), max_length=60, blank=True)
    reported_issue = models.TextField(_("reported issue"))
    accessories = models.CharField(_("accessories left"), max_length=200, blank=True)
    condition_notes = models.CharField(_("condition at reception"), max_length=255, blank=True)
    received_at = models.DateTimeField(_("received at"))
    diagnosis = models.TextField(_("diagnosis"), blank=True)
    labour = money(_("labour"))
    under_warranty_of = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                          help_text=_("Earlier repair whose warranty covers this one"))
    warranty_until = models.DateField(_("warranty until"), null=True, blank=True, editable=False)
    state = models.CharField(_("state"), max_length=12, choices=State.choices, default=State.RECEIVED)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")
    LOCKED = ("under_warranty_of", "labour", "diagnosis")


class PartLine(SectorModel):
    ticket = models.ForeignKey(RepairTicket, on_delete=models.CASCADE, related_name="parts")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    quantity = qty(_("quantity"), default=1)
    unit_price = money(_("unit price"))
    consumed = models.BooleanField(_("taken from stock"), default=False, editable=False)
