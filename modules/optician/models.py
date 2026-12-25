"""Optician (module 108): eye prescriptions, orders (frame, lenses) to the lens laboratory, fitting and delivery,
insurer share."""
from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, money


def _diop(name):
    return models.DecimalField(name, max_digits=5, decimal_places=2, null=True, blank=True)


class EyePrescription(VModel):
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                                 verbose_name=_("customer"))
    prescriber = models.CharField(_("ophthalmologist"), max_length=150)
    date = models.DateField(_("date"))
    od_sphere = _diop(_("right sphere"))
    od_cylinder = _diop(_("right cylinder"))
    od_axis = models.PositiveSmallIntegerField(_("right axis (°)"), null=True, blank=True)
    od_addition = _diop(_("right addition"))
    og_sphere = _diop(_("left sphere"))
    og_cylinder = _diop(_("left cylinder"))
    og_axis = models.PositiveSmallIntegerField(_("left axis (°)"), null=True, blank=True)
    og_addition = _diop(_("left addition"))
    pupillary_distance = models.DecimalField(_("pupillary distance (mm)"), max_digits=4, decimal_places=1,
                                             null=True, blank=True)

    class Meta:
        ordering = ["-date"]

    def __str__(self) -> str:
        return f"{self.customer} — {self.date}"


class OpticalOrder(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Quote")
        ORDERED = "ordered", _("Ordered from the laboratory")
        RECEIVED = "received", _("Received, to fit")
        DELIVERED = "delivered", _("Delivered and billed")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("delivered", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                                 verbose_name=_("customer"))
    prescription = models.ForeignKey(EyePrescription, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="orders")
    date = models.DateField(_("date"))
    laboratory = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="+", verbose_name=_("lens laboratory"))
    promised_on = models.DateField(_("promised for"), null=True, blank=True)
    insurer = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("insurer"))
    insurer_amount = money("insurer covers")
    deposit = money("deposit paid")
    total = money("total", editable=False)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", editable=False)
    ordered_at = models.DateTimeField(null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["-date", "-id"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""),
                                               name="optician_order_number")]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class OrderLine(VModel):
    class Kind(models.TextChoices):
        FRAME = "frame", _("Frame")
        LENS = "lens", _("Lens")
        CONTACT = "contact", _("Contact lenses")
        SERVICE = "service", _("Service")

    order = models.ForeignKey(OpticalOrder, on_delete=models.CASCADE, related_name="lines")
    kind = models.CharField(_("kind"), max_length=8, choices=Kind.choices)
    eye = models.CharField(_("eye"), max_length=4, blank=True,
                           choices=[("od", _("Right")), ("og", _("Left")), ("both", _("Both"))])
    product = models.ForeignKey("omni_products.Product", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("catalogue item"))
    description = models.CharField(_("description"), max_length=255)
    quantity = models.DecimalField(_("quantity"), max_digits=8, decimal_places=2, default=Decimal("1"))
    unit_price = money("unit price")
    stock_move_id = models.PositiveBigIntegerField(null=True, blank=True, editable=False)

    @property
    def amount(self) -> Decimal:
        return (self.quantity * self.unit_price).quantize(Decimal("0.01"))
