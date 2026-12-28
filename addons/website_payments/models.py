from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class WebPayment(SectorModel):
    """A payment asked from the site: what it pays (order, donation…) and where it stands."""

    class State(models.TextChoices):
        PENDING = "pending", _("Waiting for the payment")
        PAID = "paid", _("Paid")

    site = models.ForeignKey("omni_website.Site", on_delete=models.PROTECT, related_name="+", verbose_name=_("site"))
    kind = models.CharField(
        _("for"), max_length=40, help_text="website_shop.order, website_restaurant.order, donation…"
    )
    object_ref = models.CharField(_("record"), max_length=60, blank=True)
    label = models.CharField(_("label"), max_length=200)
    amount = money(_("amount"))
    payer = models.ForeignKey(
        "omni_contacts.Contact",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("payer"),
    )
    payment = models.ForeignKey(
        "omni_payments.Payment", on_delete=models.PROTECT, related_name="+", verbose_name=_("payment")
    )
    pay_url = models.CharField(_("payment link"), max_length=300, blank=True, editable=False)
    paid_at = models.DateTimeField(_("paid at"), null=True, blank=True, editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.PENDING)

    class Meta:
        ordering = ["-id"]
