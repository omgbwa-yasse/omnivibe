"""Fishing and aquaculture (module 84).
Aquaculture: ponds / cages, stocking lots, feeding from stock, sampling (biomass), mortality, water quality,
harvest. Capture: vessels and licences, closed seasons, fishing trips with logbook (catch by species,
FAO 3-alpha codes), quotas, landings and first sale (module 17)."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money, unique_code

QTY = dict(max_digits=14, decimal_places=3, default=0)


class FishSpecies(VReference):
    """Code = FAO ASFIS 3-alpha (e.g. TLP Nile tilapia, CLZ African catfish, SKJ skipjack)."""
    min_size_cm = models.DecimalField(_("minimum landing size (cm)"), max_digits=6, decimal_places=1, default=0)

    class Meta(VReference.Meta):
        constraints = [unique_code("fish_species")]


class Unit(VModel):
    """Rearing unit: pond, cage, tank."""
    code = models.CharField(max_length=20)
    kind = models.CharField(max_length=6, default="pond", choices=[("pond", _("Pond")), ("cage", _("Cage")),
                                                                   ("tank", _("Tank"))])
    volume_m3 = models.DecimalField(max_digits=10, decimal_places=2)
    max_density_kg_m3 = models.DecimalField(_("maximum density (kg/m³)"), max_digits=6, decimal_places=2, default=10)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="fish_unit_code")]


class Stocking(VModel):
    class Status(models.TextChoices):
        GROWING = "growing", _("Growing")
        HARVESTED = "harvested", _("Harvested")

    FINAL = ("harvested",)
    code = models.CharField(max_length=30)
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="stockings")
    species = models.ForeignKey(FishSpecies, on_delete=models.PROTECT, related_name="+")
    stocked_on = models.DateField()
    initial_count = models.PositiveIntegerField()
    initial_avg_g = models.DecimalField(max_digits=8, decimal_places=2)
    count = models.PositiveIntegerField(default=0, editable=False)
    avg_g = models.DecimalField(max_digits=8, decimal_places=2, default=0, editable=False)
    fingerling_cost = money("fingerling cost")
    harvested_kg = models.DecimalField(**QTY, editable=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.GROWING, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class FeedLog(VModel):
    stocking = models.ForeignKey(Stocking, on_delete=models.CASCADE, related_name="feeds")
    date = models.DateField()
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    quantity_kg = models.DecimalField(**QTY)
    cost = money("cost")


class Sampling(VModel):
    stocking = models.ForeignKey(Stocking, on_delete=models.CASCADE, related_name="samplings")
    date = models.DateField()
    fish_weighed = models.PositiveIntegerField()
    total_g = models.DecimalField(max_digits=12, decimal_places=2)
    dead = models.PositiveIntegerField(_("mortality since last record"), default=0)


class WaterReading(VModel):
    unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name="readings")
    at = models.DateTimeField()
    oxygen_mg_l = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    temperature_c = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    ph = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    ammonia_mg_l = models.DecimalField(max_digits=6, decimal_places=3, null=True, blank=True)
    alerts = models.JSONField(default=list, editable=False)


class Vessel(VModel):
    name = models.CharField(max_length=100)
    registration = models.CharField(_("registration no."), max_length=40)
    length_m = models.DecimalField(max_digits=6, decimal_places=2)
    kind = models.CharField(max_length=10, default="artisanal",
                            choices=[("artisanal", _("Artisanal (pirogue)")), ("industrial", _("Industrial"))])
    owner = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "registration"], name="fish_vessel_reg")]


class Licence(VModel):
    vessel = models.ForeignKey(Vessel, on_delete=models.CASCADE, related_name="licences")
    number = models.CharField(max_length=40)
    valid_from = models.DateField()
    valid_to = models.DateField()
    gear = models.CharField(_("authorised gear"), max_length=100)
    zone = models.CharField(_("authorised zone"), max_length=100)
    fee = money("fee")


class ClosedSeason(VModel):
    """Repos biologique: no fishing of a species (or all) between two dates."""
    species = models.ForeignKey(FishSpecies, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    start = models.DateField()
    end = models.DateField()
    zone = models.CharField(max_length=100, blank=True)


class Quota(VModel):
    vessel = models.ForeignKey(Vessel, null=True, blank=True, on_delete=models.CASCADE, related_name="quotas")
    species = models.ForeignKey(FishSpecies, on_delete=models.CASCADE, related_name="+")
    year = models.PositiveSmallIntegerField()
    tonnes = models.DecimalField(max_digits=10, decimal_places=3)


class Trip(VModel):
    class Status(models.TextChoices):
        AT_SEA = "at_sea", _("At sea")
        LANDED = "landed", _("Landed")

    FINAL = ("landed",)
    vessel = models.ForeignKey(Vessel, on_delete=models.PROTECT, related_name="trips")
    departed_at = models.DateTimeField()
    returned_at = models.DateTimeField(null=True, blank=True, editable=False)
    zone = models.CharField(max_length=100)
    gear = models.CharField(max_length=100)
    crew = models.PositiveSmallIntegerField(default=1)
    fuel_cost = money("fuel cost")
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.AT_SEA, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Catch(VModel):
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name="catches")
    species = models.ForeignKey(FishSpecies, on_delete=models.PROTECT, related_name="+")
    weight_kg = models.DecimalField(**QTY)
    undersized_kg = models.DecimalField(_("undersized, released"), **QTY)
    sold_kg = models.DecimalField(**QTY, editable=False)
    revenue = money("first-sale revenue", editable=False)


class FirstSale(VModel):
    catch = models.ForeignKey(Catch, on_delete=models.PROTECT, related_name="sales")
    buyer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    weight_kg = models.DecimalField(**QTY)
    price_kg = money("price per kg")
    invoice_number = models.CharField(max_length=40, blank=True, editable=False)
