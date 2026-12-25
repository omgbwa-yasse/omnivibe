"""Module 57 Salon de beauté / spa: treatments (linked to bookable services), staff with commission rates,
prepaid packages (n sessions), visits and commissions."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class Treatment(SectorModel):
    service = models.OneToOneField("omni_appointments.BookableService", on_delete=models.PROTECT, related_name="+")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    category = models.CharField(_("category"), max_length=20, default="hair",
                                choices=[("hair", _("Hair")), ("nails", _("Nails")), ("face", _("Face")),
                                         ("body", _("Body / massage")), ("makeup", _("Make-up"))])


class Stylist(SectorModel):
    provider = models.OneToOneField("omni_appointments.Provider", on_delete=models.PROTECT, related_name="+")
    commission_percent = models.DecimalField(_("commission %"), max_digits=5, decimal_places=2, default=10)


class Package(SectorModel):
    name = models.CharField(_("name"), max_length=120)
    treatment = models.ForeignKey(Treatment, on_delete=models.PROTECT, related_name="packages")
    sessions = models.PositiveIntegerField(_("sessions"))
    price = money(_("price"))
    validity_days = models.PositiveIntegerField(_("validity (days)"), default=180)


class PackageBalance(SectorModel):
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    package = models.ForeignKey(Package, on_delete=models.PROTECT, related_name="balances")
    remaining = models.PositiveIntegerField(_("remaining sessions"))
    expires_on = models.DateField(_("expires on"))
    LOCKED = ("remaining",)


class Visit(SectorModel):
    appointment = models.OneToOneField("omni_appointments.Appointment", on_delete=models.PROTECT, related_name="+")
    stylist = models.ForeignKey(Stylist, on_delete=models.PROTECT, related_name="visits")
    amount = money(_("amount"))
    paid_with_package = models.ForeignKey(PackageBalance, null=True, blank=True, on_delete=models.PROTECT,
                                          related_name="+")
    commission = money(_("commission"))
    date = models.DateField(_("date"))
