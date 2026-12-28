"""Online shop: products shown on the site, visitor carts (cookie token), orders."""

import secrets

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money, qty


def _token():
    return secrets.token_urlsafe(24)


class ShopListing(SectorModel):
    """A product sold on a site, with its online text and picture (else the product's own name and price)."""

    site = models.ForeignKey("omni_website.Site", on_delete=models.CASCADE, related_name="+", verbose_name=_("site"))
    product = models.ForeignKey(
        "omni_products.Product", on_delete=models.PROTECT, related_name="+", verbose_name=_("product")
    )
    title = models.CharField(_("online name"), max_length=200, blank=True)
    description = models.TextField(_("online description"), blank=True)
    image_url = models.CharField(_("picture"), max_length=500, blank=True)
    collection = models.CharField(_("collection"), max_length=60, blank=True, help_text=_("e.g. nouveautes, promo"))
    order = models.PositiveIntegerField(_("order"), default=0)
    is_published = models.BooleanField(_("shown on the site"), default=True)
    in_stock = models.BooleanField(_("available"), default=True)

    class Meta:
        ordering = ["order", "id"]
        constraints = [models.UniqueConstraint(fields=["site", "product"], name="webshop_listing_product")]


class Cart(SectorModel):
    site = models.ForeignKey("omni_website.Site", on_delete=models.CASCADE, related_name="+")
    token = models.CharField(max_length=40, unique=True, default=_token, editable=False)
    lines = models.JSONField(default=dict, blank=True, help_text='{"<listing id>": quantity}')


class WebOrder(SectorModel):
    class State(models.TextChoices):
        PLACED = "placed", _("New")
        CONFIRMED = "confirmed", _("Confirmed")
        SHIPPED = "shipped", _("Shipped")
        DELIVERED = "delivered", _("Delivered")
        CANCELLED = "cancelled", _("Cancelled")

    LOCKED = ("total", "invoice")

    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    site = models.ForeignKey("omni_website.Site", on_delete=models.PROTECT, related_name="+", verbose_name=_("site"))
    customer = models.ForeignKey(
        "omni_contacts.Contact", on_delete=models.PROTECT, related_name="+", verbose_name=_("customer")
    )
    name = models.CharField(_("name"), max_length=200)
    email = models.EmailField(_("email"), blank=True)
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    delivery = models.CharField(
        _("delivery"),
        max_length=10,
        default="pickup",
        choices=[("pickup", _("Pick-up in store")), ("delivery", _("Home delivery"))],
    )
    address = models.CharField(_("delivery address"), max_length=300, blank=True)
    notes = models.TextField(_("notes"), blank=True)
    delivery_fee = money(_("delivery fee"))
    total = money(_("total"), editable=False)
    currency = models.CharField(_("currency"), max_length=3, default="XAF")
    invoice = models.ForeignKey(
        "omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT, related_name="+", editable=False
    )
    tracking_code = models.CharField(_("tracking code"), max_length=20, editable=False, default="")
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.PLACED)

    class Meta:
        ordering = ["-id"]


class WebOrderLine(SectorModel):
    order = models.ForeignKey(WebOrder, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    label = models.CharField(_("label"), max_length=200)
    quantity = qty(_("quantity"))
    unit_price = money(_("unit price"))
