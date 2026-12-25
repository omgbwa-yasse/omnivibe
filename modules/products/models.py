"""Module 120 — central catalogue: products and services, units of measure, categories."""
from __future__ import annotations

from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, OmniReferenceModel


class UnitOfMeasure(OmniReferenceModel):
    """Reference list: unit, hour, day, kg… (labels per language)."""

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("unit of measure")
        verbose_name_plural = _("units of measure")

    def in_use(self) -> bool:
        return self.products.exists()


class ProductCategory(OmniReferenceModel):
    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("product category")
        verbose_name_plural = _("product categories")

    def in_use(self) -> bool:
        return self.products.exists()


class Product(OmniModel):
    class Kind(models.TextChoices):
        PRODUCT = "product", _("Product")
        SERVICE = "service", _("Service")

    kind = models.CharField(_("type"), max_length=10, choices=Kind.choices, default=Kind.PRODUCT)
    code = models.CharField(_("product code"), max_length=40)
    name = models.CharField(_("name"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    category = models.ForeignKey(ProductCategory, null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="products", verbose_name=_("category"))
    unit = models.ForeignKey(UnitOfMeasure, on_delete=models.PROTECT, related_name="products",
                             verbose_name=_("unit of measure"))
    sale_price = models.DecimalField(_("sale price"), max_digits=14, decimal_places=2, default=Decimal("0"),
                                     validators=[MinValueValidator(Decimal("0"))])
    purchase_price = models.DecimalField(_("purchase price"), max_digits=14, decimal_places=2, null=True,
                                         blank=True, validators=[MinValueValidator(Decimal("0"))])
    currency = models.CharField(_("currency"), max_length=3, help_text="ISO 4217")
    barcode = models.CharField(_("barcode"), max_length=64, blank=True)
    archived_at = models.DateTimeField(_("archived at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("product or service")
        verbose_name_plural = _("products and services")
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "code"], name="products_uniq_code"),
            models.UniqueConstraint(fields=["entity", "barcode"], condition=~Q(barcode=""),
                                    name="products_uniq_barcode"),
            models.CheckConstraint(condition=Q(sale_price__gte=0), name="products_sale_price_positive"),
        ]
        indexes = [models.Index(fields=["entity", "name"], name="products_entity_name")]

    def __str__(self) -> str:
        return f"{self.code} {self.name}"

    @property
    def is_active(self) -> bool:
        return self.archived_at is None
