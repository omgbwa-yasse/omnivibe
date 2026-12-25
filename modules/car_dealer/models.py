"""Module 91 Concessionnaire auto: vehicles (new and used) by VIN, test drives, trade-ins, financing,
vehicle sales."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class Vehicle(SectorModel):
    class State(models.TextChoices):
        IN_STOCK = "in_stock", _("In stock")
        RESERVED = "reserved", _("Reserved")
        SOLD = "sold", _("Sold")

    vin = models.CharField(_("VIN"), max_length=17)
    make = models.CharField(_("make"), max_length=40)
    model = models.CharField(_("model"), max_length=60)
    year = models.PositiveIntegerField(_("year"))
    mileage = models.PositiveIntegerField(_("mileage (km)"), default=0)
    condition = models.CharField(_("condition"), max_length=5, default="new",
                                 choices=[("new", _("New")), ("used", _("Used"))])
    colour = models.CharField(_("colour"), max_length=30, blank=True)
    purchase_cost = money(_("purchase cost"))
    list_price = money(_("list price"))
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.IN_STOCK)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "vin"], name="car_vin_uniq")]


class TestDrive(SectorModel):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.PROTECT, related_name="test_drives")
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    start = models.DateTimeField(_("start"))
    end = models.DateTimeField(_("end"))
    licence_number = models.CharField(_("driving licence"), max_length=40)
    state = models.CharField(_("state"), max_length=10, default="booked",
                             choices=[("booked", _("Booked")), ("done", _("Done")), ("cancelled", _("Cancelled"))])
    feedback = models.TextField(_("feedback"), blank=True)


class TradeIn(SectorModel):
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    vin = models.CharField(_("VIN"), max_length=17)
    make = models.CharField(_("make"), max_length=40)
    model = models.CharField(_("model"), max_length=60)
    year = models.PositiveIntegerField(_("year"))
    mileage = models.PositiveIntegerField(_("mileage (km)"))
    valuation = money(_("valuation"))
    state = models.CharField(_("state"), max_length=10, default="proposed",
                             choices=[("proposed", _("Proposed")), ("accepted", _("Accepted")),
                                      ("refused", _("Refused"))])
    stock_vehicle = models.ForeignKey(Vehicle, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    LOCKED = ("stock_vehicle",)


class VehicleSale(SectorModel):
    vehicle = models.OneToOneField(Vehicle, on_delete=models.PROTECT, related_name="sale")
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    price = money(_("agreed price"))
    trade_in = models.ForeignKey(TradeIn, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    down_payment = money(_("down payment"))
    lender = models.CharField(_("lender"), max_length=80, blank=True)
    months = models.PositiveIntegerField(_("financing months"), default=0)
    annual_rate = models.DecimalField(_("annual rate %"), max_digits=5, decimal_places=2, default=0)
    monthly_payment = money(_("monthly payment"), editable=False)
    state = models.CharField(_("state"), max_length=10, default="reserved",
                             choices=[("reserved", _("Reserved")), ("delivered", _("Delivered")),
                                      ("cancelled", _("Cancelled"))])
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")
