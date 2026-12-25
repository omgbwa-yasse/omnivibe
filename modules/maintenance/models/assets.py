"""SD01–SD04: sites, locations, equipment, meters, spare parts (docs/06-classes.md)."""
from __future__ import annotations

import secrets

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, Unit

from .reference import Criticality, EquipmentType

MONEY = {"max_digits": 14, "decimal_places": 2}


def _qr_token() -> str:
    return secrets.token_urlsafe(12)


class Site(OmniModel):
    code = models.SlugField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="maintenance_sites", verbose_name=_("unit"))
    address = models.TextField(_("address"), blank=True)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("site")
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="maint_site_uniq_code")]

    def __str__(self) -> str:
        return self.name


class Location(OmniModel):
    class Kind(models.TextChoices):
        BUILDING = "building", _("Building")
        FLOOR = "floor", _("Floor")
        ROOM = "room", _("Room / workshop")
        AREA = "area", _("Area")

    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="locations", verbose_name=_("site"))
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    code = models.SlugField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.AREA)

    class Meta:
        verbose_name = _("location")
        ordering = ["site", "code"]
        constraints = [models.UniqueConstraint(fields=["site", "code"], name="maint_location_uniq_code")]

    def __str__(self) -> str:
        return f"{self.site} / {self.name}"


class Equipment(OmniModel):
    class Status(models.TextChoices):
        IN_SERVICE = "in_service", _("In service")
        DOWN = "down", _("Down")
        OUT_OF_SERVICE = "out_of_service", _("Out of service")
        SCRAPPED = "scrapped", _("Scrapped")

    code = models.CharField(_("code"), max_length=40, editable=False)
    name = models.CharField(_("name"), max_length=200)
    type = models.ForeignKey(EquipmentType, on_delete=models.PROTECT, related_name="equipment", verbose_name=_("type"))
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="equipment", verbose_name=_("site"))
    location = models.ForeignKey(Location, null=True, blank=True, on_delete=models.PROTECT, related_name="equipment",
                                 verbose_name=_("location"))
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="components",
                               verbose_name=_("parent equipment"))
    criticality = models.CharField(_("criticality"), max_length=1, choices=Criticality.choices, blank=True)
    status = models.CharField(_("status"), max_length=16, choices=Status.choices, default=Status.IN_SERVICE,
                              editable=False)
    status_reason = models.CharField(_("status reason"), max_length=300, blank=True, editable=False)
    manufacturer = models.CharField(_("manufacturer"), max_length=120, blank=True)
    model_ref = models.CharField(_("model"), max_length=120, blank=True)
    serial_number = models.CharField(_("serial number"), max_length=120, blank=True)
    commissioned_on = models.DateField(_("commissioned on"), null=True, blank=True)
    warranty_until = models.DateField(_("warranty until"), null=True, blank=True)
    replacement_value = models.DecimalField(_("replacement value"), null=True, blank=True, **MONEY)
    specs = models.JSONField(_("technical characteristics"), default=dict, blank=True)
    scrapped_on = models.DateField(_("scrapped on"), null=True, blank=True, editable=False)
    qr_token = models.CharField(max_length=32, default=_qr_token, editable=False, unique=True)

    class Meta:
        verbose_name = _("equipment")
        verbose_name_plural = _("equipment")
        ordering = ["code"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "code"], name="maint_equipment_uniq_code"),
            models.CheckConstraint(condition=~Q(status="scrapped") | Q(scrapped_on__isnull=False),
                                   name="maint_equipment_scrapped_has_date"),
        ]
        indexes = [models.Index(fields=["entity", "status"]), models.Index(fields=["entity", "site"])]

    def __str__(self) -> str:
        return f"{self.code} {self.name}"

    @property
    def is_scrapped(self) -> bool:
        return self.status == self.Status.SCRAPPED


class EquipmentMove(OmniModel):
    """T4 — traced move between locations."""
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name="moves")
    from_location = models.ForeignKey(Location, null=True, on_delete=models.PROTECT, related_name="+")
    to_location = models.ForeignKey(Location, null=True, on_delete=models.PROTECT, related_name="+")
    reason = models.CharField(_("reason"), max_length=300, blank=True)

    class Meta:
        ordering = ["-created_at"]


class Meter(OmniModel):
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name="meters")
    name = models.CharField(_("name"), max_length=80)
    unit = models.CharField(_("unit"), max_length=20)
    current_value = models.DecimalField(_("current value"), max_digits=14, decimal_places=2, default=0,
                                        editable=False)
    last_read_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("meter")
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.unit})"


class MeterReading(OmniModel):
    """Append-only: a wrong reading is corrected by a new one."""
    meter = models.ForeignKey(Meter, on_delete=models.CASCADE, related_name="readings")
    value = models.DecimalField(_("value"), max_digits=14, decimal_places=2)
    read_at = models.DateTimeField(_("read at"))
    note = models.CharField(_("note"), max_length=200, blank=True)

    class Meta:
        ordering = ["-read_at"]


class SparePart(OmniModel):
    code = models.CharField(_("code"), max_length=40)
    name = models.CharField(_("name"), max_length=200)
    unit = models.CharField(_("unit"), max_length=20, default="pc")
    unit_cost = models.DecimalField(_("unit cost"), default=0, **MONEY)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("spare part")
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="maint_part_uniq_code")]

    def __str__(self) -> str:
        return f"{self.code} {self.name}"


class EquipmentPart(OmniModel):
    """Bill of materials: parts that fit an equipment."""
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name="parts")
    part = models.ForeignKey(SparePart, on_delete=models.PROTECT, related_name="equipment_links")
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=1)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["equipment", "part"], name="maint_bom_uniq")]
