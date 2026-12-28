"""Variants: attributes and values of a model article, each combination being a real article of module products."""
from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Attribute(SectorModel):
    name = models.CharField(_("name"), max_length=60, help_text="Taille, Couleur, Contenance…")
    code = models.SlugField(_("code"), max_length=20)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="pv_attr_code_uniq")]


class Value(SectorModel):
    attribute = models.ForeignKey(Attribute, on_delete=models.CASCADE, related_name="values")
    name = models.CharField(_("value"), max_length=60)
    code = models.SlugField(_("code"), max_length=12, help_text="ajouté au code de l'article : M, ROUGE, 1L…")
    price_extra = models.DecimalField(_("price extra"), max_digits=14, decimal_places=2, default=Decimal("0"))
    order = models.PositiveSmallIntegerField(_("order"), default=0)

    class Meta:
        ordering = ["attribute", "order", "name"]
        constraints = [models.UniqueConstraint(fields=["attribute", "code"], name="pv_value_code_uniq")]


class Template(SectorModel):
    product = models.OneToOneField("omni_products.Product", on_delete=models.CASCADE, related_name="+",
                                   verbose_name=_("model article"))
    attributes = models.ManyToManyField(Attribute, related_name="+", verbose_name=_("attributes"))

    class Meta:
        ordering = ["-id"]


class Variant(SectorModel):
    template = models.ForeignKey(Template, on_delete=models.CASCADE, related_name="variants")
    product = models.OneToOneField("omni_products.Product", on_delete=models.PROTECT, related_name="+",
                                   verbose_name=_("article"))
    values = models.ManyToManyField(Value, related_name="+", verbose_name=_("values"))
    key = models.CharField(_("combination"), max_length=200, editable=False)

    class Meta:
        ordering = ["template", "key"]
        constraints = [models.UniqueConstraint(fields=["template", "key"], name="pv_variant_key_uniq")]
