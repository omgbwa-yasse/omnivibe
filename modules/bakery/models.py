"""Module 54 Boulangerie / production alimentaire: recipes with yield, daily production plans,
production orders with lots and best-before dates, losses and unsold goods."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, qty


class Recipe(SectorModel):
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+",
                                help_text=_("Finished product"))
    name = models.CharField(_("name"), max_length=120)
    batch_yield = qty(_("yield per batch"))
    shelf_life_days = models.PositiveIntegerField(_("shelf life (days)"), default=1)
    is_active = models.BooleanField(_("active"), default=True)


class RecipeIngredient(SectorModel):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="ingredients")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    quantity = qty(_("quantity per batch"))


class ProductionOrder(SectorModel):
    class State(models.TextChoices):
        PLANNED = "planned", _("Planned")
        DONE = "done", _("Produced")
        CANCELLED = "cancelled", _("Cancelled")

    recipe = models.ForeignKey(Recipe, on_delete=models.PROTECT, related_name="orders")
    date = models.DateField(_("production date"))
    batches = qty(_("batches"))
    produced_quantity = qty(_("quantity produced"))
    lot = models.ForeignKey("omni_stock.Lot", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.PLANNED)
    LOCKED = ("produced_quantity", "lot")


class LossRecord(SectorModel):
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    lot = models.ForeignKey("omni_stock.Lot", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    date = models.DateField(_("date"))
    quantity = qty(_("quantity"))
    reason = models.CharField(_("reason"), max_length=12,
                              choices=[("unsold", _("Unsold")), ("burnt", _("Burnt / failed")),
                                       ("expired", _("Expired")), ("donated", _("Donated")), ("other", _("Other"))])
