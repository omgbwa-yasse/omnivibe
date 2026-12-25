"""Module 19 Stock: warehouses, lots with expiry, quantities on hand, traced moves (T4),
reorder rules and physical inventories."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money, qty


class Warehouse(SectorModel):
    code = models.SlugField(_("code"), max_length=20)
    name = models.CharField(_("name"), max_length=120)
    kind = models.CharField(_("kind"), max_length=12, default="internal",
                            choices=[("internal", _("Internal")), ("vehicle", _("Vehicle")),
                                     ("tank", _("Tank")), ("transit", _("Transit"))])
    is_default = models.BooleanField(_("default"), default=False)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="stock_wh_uniq_code")]

    def __str__(self) -> str:
        return self.name


class Lot(SectorModel):
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    code = models.CharField(_("lot"), max_length=60)
    expiry_date = models.DateField(_("expiry date"), null=True, blank=True)
    produced_on = models.DateField(_("production date"), null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "product", "code"], name="stock_lot_uniq")]


class Quant(SectorModel):
    """Quantity on hand per product, warehouse and lot (maintained only by services.move)."""
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="quants")
    lot = models.ForeignKey(Lot, null=True, blank=True, on_delete=models.PROTECT, related_name="quants")
    quantity = qty(_("quantity"), editable=False)
    average_cost = money(_("average cost"), editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["product", "warehouse", "lot"], name="stock_quant_uniq",
                                               nulls_distinct=False)]


class StockMove(SectorModel):
    class Kind(models.TextChoices):
        RECEIPT = "receipt", _("Receipt")
        ISSUE = "issue", _("Issue / sale")
        TRANSFER = "transfer", _("Transfer")
        ADJUSTMENT = "adjustment", _("Inventory adjustment")
        LOSS = "loss", _("Loss / waste")
        CONSUMPTION = "consumption", _("Production consumption")
        PRODUCTION = "production", _("Production output")
        RETURN = "return", _("Customer return")

    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices)
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    quantity = qty(_("quantity"))
    source = models.ForeignKey(Warehouse, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    destination = models.ForeignKey(Warehouse, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    lot = models.ForeignKey(Lot, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    unit_cost = money(_("unit cost"))
    date = models.DateTimeField(_("date"))
    reference = models.CharField(_("reference"), max_length=120, blank=True)
    reason = models.CharField(_("reason"), max_length=255, blank=True)

    class Meta:
        ordering = ["-date", "-id"]
        indexes = [models.Index(fields=["entity", "product", "date"], name="stock_move_prod_date")]


class ReorderRule(SectorModel):
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="+")
    minimum = qty(_("minimum"))
    maximum = qty(_("maximum"))

    class Meta:
        constraints = [models.UniqueConstraint(fields=["product", "warehouse"], name="stock_reorder_uniq")]


class Inventory(SectorModel):
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="inventories")
    date = models.DateField(_("date"))
    state = models.CharField(_("state"), max_length=10, default="draft",
                             choices=[("draft", _("Draft")), ("validated", _("Validated")),
                                      ("cancelled", _("Cancelled"))])


class InventoryLine(SectorModel):
    inventory = models.ForeignKey(Inventory, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    lot = models.ForeignKey(Lot, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    theoretical = qty(_("theoretical quantity"), editable=False)
    counted = qty(_("counted quantity"))
