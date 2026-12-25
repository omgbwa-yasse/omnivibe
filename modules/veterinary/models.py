"""Veterinary clinic (module 52): animals and owners, consultations with care and medicines from stock,
vaccinations with booster reminders."""
from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, money

SPECIES = [("dog", _("Dog")), ("cat", _("Cat")), ("bird", _("Bird")), ("rabbit", _("Rabbit")),
           ("bovine", _("Bovine")), ("ovine", _("Sheep / goat")), ("pig", _("Pig")), ("horse", _("Horse")),
           ("poultry", _("Poultry")), ("other", _("Other"))]


class Animal(VModel):
    owner = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                              verbose_name=_("owner"))
    name = models.CharField(_("name"), max_length=100)
    species = models.CharField(_("species"), max_length=8, choices=SPECIES)
    breed = models.CharField(_("breed"), max_length=100, blank=True)
    sex = models.CharField(_("sex"), max_length=2, blank=True,
                           choices=[("m", _("Male")), ("f", _("Female")), ("mn", _("Neutered male")),
                                    ("fn", _("Spayed female"))])
    birth_date = models.DateField(_("birth date"), null=True, blank=True)
    microchip = models.CharField(_("microchip (ISO 11784)"), max_length=15, blank=True)
    weight = models.DecimalField(_("weight (kg)"), max_digits=7, decimal_places=2, null=True, blank=True)
    deceased_on = models.DateField(_("deceased on"), null=True, blank=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["entity", "microchip"], condition=~Q(microchip=""),
                                               name="vet_microchip_unique")]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_species_display()})"


class Visit(VModel):
    class Status(models.TextChoices):
        OPEN = "open", _("In progress")
        CLOSED = "closed", _("Closed and billed")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("closed", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    animal = models.ForeignKey(Animal, on_delete=models.PROTECT, related_name="visits")
    date = models.DateField(_("date"))
    reason = models.TextField(_("reason for visit"))
    weight = models.DecimalField(_("weight (kg)"), max_digits=7, decimal_places=2, null=True, blank=True)
    temperature = models.DecimalField(_("temperature (°C)"), max_digits=4, decimal_places=1, null=True, blank=True)
    examination = models.TextField(_("clinical examination"), blank=True)
    diagnosis = models.TextField(_("diagnosis"), blank=True)
    total = money("total", editable=False)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["-date", "-id"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""),
                                               name="vet_visit_number")]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class VisitLine(VModel):
    visit = models.ForeignKey(Visit, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey("omni_products.Product", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("medicine or product"))
    description = models.CharField(_("description"), max_length=255)
    quantity = models.DecimalField(_("quantity"), max_digits=10, decimal_places=2, default=Decimal("1"))
    unit_price = money("unit price")
    stock_move_id = models.PositiveBigIntegerField(null=True, blank=True, editable=False)

    @property
    def amount(self) -> Decimal:
        return (self.quantity * self.unit_price).quantize(Decimal("0.01"))


class Vaccination(VModel):
    animal = models.ForeignKey(Animal, on_delete=models.PROTECT, related_name="vaccinations")
    vaccine = models.CharField(_("vaccine"), max_length=150)
    batch = models.CharField(_("batch"), max_length=60, blank=True)
    date = models.DateField(_("date"))
    booster_months = models.PositiveSmallIntegerField(_("booster after (months)"), default=12)
    next_due = models.DateField(_("next booster"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["next_due"]
