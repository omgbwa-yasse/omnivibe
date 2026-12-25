"""Module 56 Quincaillerie / matériaux: units of sale (bag, tonne, metre…) converted to the stock unit,
quantity price tiers (retail / wholesale), customer credit accounts with limits."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money, qty


class SaleUnit(SectorModel):
    product = models.ForeignKey("omni_products.Product", on_delete=models.CASCADE, related_name="+")
    name = models.CharField(_("unit"), max_length=30, help_text="sac, tonne, carton, mètre…")
    factor = qty(_("stock units per sale unit"))
    price = money(_("price per sale unit"), null=True, blank=True, default=None)


class PriceTier(SectorModel):
    product = models.ForeignKey("omni_products.Product", on_delete=models.CASCADE, related_name="+")
    min_quantity = qty(_("from quantity (stock units)"))
    unit_price = money(_("unit price"))


class CreditAccount(SectorModel):
    customer = models.OneToOneField("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    limit = money(_("credit limit"))
    max_days = models.PositiveIntegerField(_("payment within (days)"), default=30)
    blocked = models.BooleanField(_("blocked"), default=False)
