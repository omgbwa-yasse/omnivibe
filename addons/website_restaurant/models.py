from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class FoodOrder(SectorModel):
    class State(models.TextChoices):
        PLACED = "placed", _("New")
        ACCEPTED = "accepted", _("Sent to the kitchen")
        DONE = "done", _("Collected / delivered")
        REFUSED = "refused", _("Refused")

    LOCKED = ("total", "restaurant_order")

    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    site = models.ForeignKey("omni_website.Site", on_delete=models.PROTECT, related_name="+", verbose_name=_("site"))
    customer = models.ForeignKey(
        "omni_contacts.Contact", on_delete=models.PROTECT, related_name="+", verbose_name=_("customer")
    )
    name = models.CharField(_("name"), max_length=200)
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    mode = models.CharField(
        _("mode"), max_length=10, default="pickup", choices=[("pickup", _("Takeaway")), ("delivery", _("Delivery"))]
    )
    address = models.CharField(_("address"), max_length=300, blank=True)
    wanted_at = models.DateTimeField(_("wanted for"), null=True, blank=True)
    items = models.JSONField(
        _("items"),
        default=list,
        editable=False,
        help_text='[{"item": id, "label": "…", "quantity": 2, "unit_price": "1500"}]',
    )
    notes = models.TextField(_("notes"), blank=True)
    delivery_fee = money(_("delivery fee"))
    total = money(_("total"), editable=False)
    refusal_reason = models.CharField(_("reason"), max_length=200, blank=True)
    restaurant_order = models.ForeignKey(
        "omni_restaurant.RestaurantOrder",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        editable=False,
    )
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.PLACED)

    class Meta:
        ordering = ["-id"]


class TableBooking(SectorModel):
    class State(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        CONFIRMED = "confirmed", _("Confirmed")
        DECLINED = "declined", _("Declined")
        SEATED = "seated", _("Seated")
        NO_SHOW = "no_show", _("No show")

    site = models.ForeignKey("omni_website.Site", on_delete=models.PROTECT, related_name="+", verbose_name=_("site"))
    customer = models.ForeignKey(
        "omni_contacts.Contact", on_delete=models.PROTECT, related_name="+", verbose_name=_("customer")
    )
    name = models.CharField(_("name"), max_length=200)
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    start = models.DateTimeField(_("date and time"))
    covers = models.PositiveIntegerField(_("covers"))
    table = models.ForeignKey(
        "omni_restaurant.Table",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("table"),
    )
    notes = models.TextField(_("notes"), blank=True)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.REQUESTED)

    class Meta:
        ordering = ["start"]
