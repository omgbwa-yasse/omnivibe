"""Pharmacy (module 41): medicine records on catalogue items, prescriptions, dispensing by lot (FEFO, expiry),
controlled-drug register, insurer share."""
from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, money

FORMS = [("tablet", _("Tablet")), ("capsule", _("Capsule")), ("syrup", _("Syrup")), ("injection", _("Injection")),
         ("ointment", _("Ointment")), ("drops", _("Drops")), ("suppository", _("Suppository")), ("other", _("Other"))]


class Medicine(VModel):
    product = models.OneToOneField("omni_products.Product", on_delete=models.PROTECT, related_name="+",
                                   verbose_name=_("catalogue item"))
    inn = models.CharField(_("international non-proprietary name (INN)"), max_length=150)
    form = models.CharField(_("dosage form"), max_length=12, choices=FORMS)
    strength = models.CharField(_("strength"), max_length=60, blank=True)
    atc_code = models.CharField(_("ATC code"), max_length=8, blank=True)
    prescription_required = models.BooleanField(_("prescription required"), default=False)
    controlled = models.BooleanField(_("controlled drug (narcotic, psychotropic)"), default=False)

    class Meta:
        ordering = ["inn"]

    def __str__(self) -> str:
        return f"{self.product.name} ({self.inn} {self.strength})".strip()


class Prescription(VModel):
    class Status(models.TextChoices):
        RECEIVED = "received", _("Received")
        PARTIAL = "partial", _("Partly dispensed")
        DISPENSED = "dispensed", _("Fully dispensed")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("dispensed", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    patient = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("patient"))
    prescriber = models.CharField(_("prescriber"), max_length=150)
    prescribed_on = models.DateField(_("prescribed on"))
    insurer = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("insurer"))
    coverage_percent = models.DecimalField(_("insurer coverage (%)"), max_digits=5, decimal_places=2,
                                           default=Decimal("0"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.RECEIVED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["-prescribed_on", "-id"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""),
                                               name="pharmacy_prescription_number")]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class PrescriptionLine(VModel):
    prescription = models.ForeignKey(Prescription, on_delete=models.CASCADE, related_name="lines")
    medicine = models.ForeignKey(Medicine, on_delete=models.PROTECT, related_name="+")
    quantity = models.DecimalField(_("quantity prescribed"), max_digits=10, decimal_places=2)
    dispensed = models.DecimalField(_("quantity dispensed"), max_digits=10, decimal_places=2, default=Decimal("0"),
                                    editable=False)
    dosage = models.CharField(_("dosage"), max_length=200, blank=True)

    class Meta:
        ordering = ["id"]


class Dispensation(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        DONE = "done", _("Dispensed")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("done", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    date = models.DateField(_("date"))
    patient = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("patient"))
    prescription = models.ForeignKey(Prescription, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="dispensations")
    total = money("total", editable=False)
    insurer_share = money("insurer share", editable=False)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["-date", "-id"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""),
                                               name="pharmacy_dispensation_number")]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class DispensationLine(VModel):
    dispensation = models.ForeignKey(Dispensation, on_delete=models.CASCADE, related_name="lines")
    medicine = models.ForeignKey(Medicine, on_delete=models.PROTECT, related_name="+")
    quantity = models.DecimalField(_("quantity"), max_digits=10, decimal_places=2)
    unit_price = money("unit price")
    lots = models.JSONField(_("lots used"), default=list, blank=True, editable=False)

    class Meta:
        ordering = ["id"]

    @property
    def amount(self) -> Decimal:
        return (self.quantity * self.unit_price).quantize(Decimal("0.01"))


class ControlledRegister(VModel):
    """RG02 register of controlled drugs: one line per lot dispensed, never changed."""
    date = models.DateField(_("date"))
    medicine = models.ForeignKey(Medicine, on_delete=models.PROTECT, related_name="+")
    lot = models.CharField(_("lot"), max_length=60)
    quantity = models.DecimalField(_("quantity"), max_digits=10, decimal_places=2)
    patient = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("patient"))
    prescriber = models.CharField(_("prescriber"), max_length=150)
    prescription_number = models.CharField(_("prescription"), max_length=40)
    dispensation_number = models.CharField(_("dispensation"), max_length=40)

    class Meta:
        ordering = ["-date", "-id"]
