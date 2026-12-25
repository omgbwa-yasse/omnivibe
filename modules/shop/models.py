"""Module 44 Boutique: variants (size, colour…), promotions, supplier catalogue, sales at the till."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class Attribute(SectorModel):
    name = models.CharField(_("name"), max_length=40, help_text="Taille, Couleur…")
    values = models.JSONField(_("values"), default=list)


class Variant(SectorModel):
    """A sellable variant: its own product (stock, barcode) linked to a parent template product."""
    template = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    product = models.OneToOneField("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    attributes = models.JSONField(_("attributes"), default=dict, help_text='{"Taille": "M", "Couleur": "Rouge"}')
    price_extra = money(_("price extra"))


class Promotion(SectorModel):
    name = models.CharField(_("name"), max_length=120)
    percent = models.DecimalField(_("discount %"), max_digits=5, decimal_places=2)
    start_date = models.DateField(_("start"))
    end_date = models.DateField(_("end"))
    products = models.ManyToManyField("omni_products.Product", blank=True, related_name="+",
                                      help_text=_("Empty = whole shop"))
    min_quantity = models.PositiveIntegerField(_("minimum quantity"), default=1)
    is_active = models.BooleanField(_("active"), default=True)


class LoyaltyAccount(SectorModel):
    customer = models.OneToOneField("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    points = models.PositiveIntegerField(_("points"), default=0)
