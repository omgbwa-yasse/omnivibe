"""Module 55 Station-service: tanks (each a stock warehouse), pumps and nozzles, team shifts with index
readings, dip measurements and deliveries."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money, qty


class Tank(SectorModel):
    code = models.CharField(_("code"), max_length=20)
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+",
                                help_text=_("Fuel: super, gasoil, pétrole…"))
    warehouse = models.OneToOneField("omni_stock.Warehouse", on_delete=models.PROTECT, related_name="+")
    capacity = qty(_("capacity (L)"))
    alert_level = qty(_("alert level (L)"))


class Pump(SectorModel):
    code = models.CharField(_("code"), max_length=20)
    tank = models.ForeignKey(Tank, on_delete=models.PROTECT, related_name="pumps")
    current_index = qty(_("current index"), editable=False)
    is_active = models.BooleanField(_("active"), default=True)


class Shift(SectorModel):
    team = models.CharField(_("team"), max_length=80)
    attendant = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="+")
    started_at = models.DateTimeField(_("start"))
    ended_at = models.DateTimeField(_("end"), null=True, blank=True)
    state = models.CharField(_("state"), max_length=10, default="open",
                             choices=[("open", _("Open")), ("closed", _("Closed"))])
    cash_declared = money(_("cash declared"), null=True, blank=True)
    amount_due = money(_("amount due"), editable=False)
    shortage = models.DecimalField(_("shortage (−) / surplus (+)"), max_digits=14, decimal_places=2, default=0,
                                   editable=False)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")


class PumpReading(SectorModel):
    shift = models.ForeignKey(Shift, on_delete=models.CASCADE, related_name="readings")
    pump = models.ForeignKey(Pump, on_delete=models.PROTECT, related_name="readings")
    opening_index = qty(_("opening index"))
    closing_index = qty(_("closing index"), null=True, blank=True)
    unit_price = money(_("price per litre"))
    litres = qty(_("litres sold"), editable=False)
    amount = money(_("amount"), editable=False)


class TankDip(SectorModel):
    tank = models.ForeignKey(Tank, on_delete=models.PROTECT, related_name="dips")
    measured_at = models.DateTimeField(_("measured at"))
    measured_volume = qty(_("measured volume (L)"))
    book_volume = qty(_("book volume (L)"), editable=False)
    variance = qty(_("variance (L)"), editable=False)


class Delivery(SectorModel):
    tank = models.ForeignKey(Tank, on_delete=models.PROTECT, related_name="deliveries")
    supplier = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="+")
    date = models.DateTimeField(_("date"))
    volume = qty(_("volume (L)"))
    unit_cost = money(_("cost per litre"))
    delivery_note = models.CharField(_("delivery note"), max_length=60, blank=True)
