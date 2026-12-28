"""Image gallery of an article."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Image(SectorModel):
    product = models.ForeignKey("omni_products.Product", on_delete=models.CASCADE, related_name="+",
                                verbose_name=_("article"))
    file = models.ImageField(_("image"), upload_to="products_images/")
    alt = models.CharField(_("alternative text"), max_length=200, blank=True)
    is_main = models.BooleanField(_("main image"), default=False)
    order = models.PositiveSmallIntegerField(_("order"), default=0)
    width = models.PositiveIntegerField(_("width"), default=0, editable=False)
    height = models.PositiveIntegerField(_("height"), default=0, editable=False)
    size = models.PositiveIntegerField(_("size (bytes)"), default=0, editable=False)

    class Meta:
        ordering = ["product", "-is_main", "order", "id"]
