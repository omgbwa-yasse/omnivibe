"""Livestock (module 83): species with gestation, individually identified animals (cattle, small ruminants,
pigs) and batches (poultry, fish-free), weighings, health treatments with withdrawal periods, vaccination
plans, reproduction (service, pregnancy check, birth), feed from stock (module 19), mortality, sales."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money, unique_code

QTY = dict(max_digits=12, decimal_places=3, default=0)


class Species(VReference):
    gestation_days = models.PositiveSmallIntegerField(_("gestation / incubation (days)"), default=0)
    managed_as = models.CharField(max_length=10, default="animal",
                                  choices=[("animal", _("Individual animals")), ("batch", _("Batches"))])

    class Meta(VReference.Meta):
        constraints = [unique_code("ls_species")]


class Animal(VModel):
    class Status(models.TextChoices):
        ALIVE = "alive", _("Present")
        SOLD = "sold", _("Sold")
        SLAUGHTERED = "slaughtered", _("Slaughtered")
        DEAD = "dead", _("Dead")

    FINAL = ("sold", "slaughtered", "dead")
    tag = models.CharField(_("identification (ear tag)"), max_length=40)
    species = models.ForeignKey(Species, on_delete=models.PROTECT, related_name="+")
    breed = models.CharField(max_length=60, blank=True)
    sex = models.CharField(max_length=1, choices=[("F", _("Female")), ("M", _("Male"))])
    born_on = models.DateField(null=True, blank=True)
    mother = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="offspring")
    father = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    origin = models.CharField(max_length=10, default="born", choices=[("born", _("Born on farm")),
                                                                      ("bought", _("Bought"))])
    pen = models.CharField(_("pen / pasture"), max_length=60, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ALIVE, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "tag"], name="ls_animal_tag")]

    def __str__(self) -> str:
        return self.tag


class Batch(VModel):
    """Band of poultry (or other group) followed as a whole."""
    class Status(models.TextChoices):
        ACTIVE = "active", _("In progress")
        CLOSED = "closed", _("Closed (sold out)")

    FINAL = ("closed",)
    code = models.CharField(max_length=30)
    species = models.ForeignKey(Species, on_delete=models.PROTECT, related_name="+")
    placed_on = models.DateField(_("placed on"))
    initial_count = models.PositiveIntegerField()
    count = models.PositiveIntegerField(editable=False, default=0)
    chick_cost = money("purchase cost")
    house = models.CharField(_("house"), max_length=60, blank=True)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.ACTIVE, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="ls_batch_code")]


class Weighing(VModel):
    animal = models.ForeignKey(Animal, null=True, blank=True, on_delete=models.CASCADE, related_name="weighings")
    batch = models.ForeignKey(Batch, null=True, blank=True, on_delete=models.CASCADE, related_name="weighings")
    date = models.DateField()
    weight_kg = models.DecimalField(_("weight (kg, average for a batch)"), max_digits=8, decimal_places=3)


class Treatment(VModel):
    """Health register (registre d'élevage): who treated, with what, withdrawal periods."""
    animal = models.ForeignKey(Animal, null=True, blank=True, on_delete=models.CASCADE, related_name="treatments")
    batch = models.ForeignKey(Batch, null=True, blank=True, on_delete=models.CASCADE, related_name="treatments")
    date = models.DateField()
    kind = models.CharField(max_length=10, choices=[("vaccine", _("Vaccination")), ("cure", _("Treatment")),
                                                    ("deworm", _("Deworming"))])
    product = models.ForeignKey("omni_products.Product", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")
    product_name = models.CharField(max_length=120, blank=True)
    dose = models.DecimalField(**QTY)
    vet = models.CharField(_("veterinarian / prescription"), max_length=120, blank=True)
    meat_withdrawal_days = models.PositiveSmallIntegerField(default=0)
    milk_withdrawal_days = models.PositiveSmallIntegerField(default=0)
    egg_withdrawal_days = models.PositiveSmallIntegerField(default=0)


class Breeding(VModel):
    class Status(models.TextChoices):
        SERVED = "served", _("Served / inseminated")
        PREGNANT = "pregnant", _("Pregnant")
        EMPTY = "empty", _("Not pregnant")
        BORN = "born", _("Birth recorded")
        LOST = "lost", _("Abortion / loss")

    FINAL = ("empty", "born", "lost")
    female = models.ForeignKey(Animal, on_delete=models.PROTECT, related_name="breedings")
    male = models.ForeignKey(Animal, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    method = models.CharField(max_length=4, default="nat", choices=[("nat", _("Natural")), ("ai", _("AI"))])
    served_on = models.DateField()
    expected_on = models.DateField(null=True, blank=True, editable=False)
    born_count = models.PositiveSmallIntegerField(default=0, editable=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SERVED, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Feeding(VModel):
    batch = models.ForeignKey(Batch, null=True, blank=True, on_delete=models.CASCADE, related_name="feedings")
    pen = models.CharField(max_length=60, blank=True)
    date = models.DateField()
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    quantity_kg = models.DecimalField(**QTY)
    cost = money("cost")


class Mortality(VModel):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="mortalities")
    date = models.DateField()
    count = models.PositiveIntegerField()
    cause = models.CharField(max_length=120, blank=True)


class Sale(VModel):
    buyer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    date = models.DateField()
    animal = models.ForeignKey(Animal, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    batch = models.ForeignKey(Batch, null=True, blank=True, on_delete=models.PROTECT, related_name="sales")
    count = models.PositiveIntegerField(default=1)
    weight_kg = models.DecimalField(**QTY)
    amount = money("amount")
    slaughter = models.BooleanField(_("for slaughter"), default=True)
    invoice_number = models.CharField(max_length=40, blank=True, editable=False)
