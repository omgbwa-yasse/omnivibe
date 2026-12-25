"""Farm (module 82): plots, crops and varieties, seasons, crop cycles, field operations with inputs taken
from stock (module 19), phytosanitary intervals, harvest lots with traceability (GlobalG.A.P.-style
plot → lot → buyer), costs and margins per hectare. Equipment upkeep belongs to 35 Maintenance."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money, unique_code

QTY = dict(max_digits=14, decimal_places=3, default=0)


class Plot(VModel):
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    area_ha = models.DecimalField(_("area (ha)"), max_digits=10, decimal_places=4)
    soil = models.CharField(_("soil type"), max_length=80, blank=True)
    irrigated = models.BooleanField(default=False)
    tenure = models.CharField(_("tenure"), max_length=10, default="owned",
                              choices=[("owned", _("Owned")), ("rented", _("Rented")), ("customary", _("Customary"))])
    geometry = models.JSONField(_("boundary (GeoJSON)"), null=True, blank=True)
    organic = models.BooleanField(_("certified organic"), default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="farm_plot_code")]

    def __str__(self) -> str:
        return self.code


class Crop(VReference):
    family = models.CharField(_("botanical family"), max_length=60, blank=True,
                              help_text=_("Used by the rotation rule (e.g. Solanaceae)"))
    unit = models.CharField(_("harvest unit"), max_length=10, default="kg")
    perennial = models.BooleanField(default=False)

    class Meta(VReference.Meta):
        constraints = [unique_code("farm_crop")]


class Season(VModel):
    code = models.CharField(max_length=20)
    name = models.CharField(max_length=80)
    start = models.DateField()
    end = models.DateField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="farm_season_code")]


class CropCycle(VModel):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        GROWING = "growing", _("Growing")
        HARVESTED = "harvested", _("Harvested")
        FAILED = "failed", _("Failed / destroyed")

    FINAL = ("harvested", "failed")
    plot = models.ForeignKey(Plot, on_delete=models.PROTECT, related_name="cycles")
    season = models.ForeignKey(Season, on_delete=models.PROTECT, related_name="cycles")
    crop = models.ForeignKey(Crop, on_delete=models.PROTECT, related_name="+")
    variety = models.CharField(max_length=80, blank=True)
    area_ha = models.DecimalField(_("area sown (ha)"), max_digits=10, decimal_places=4)
    expected_yield = models.DecimalField(_("expected yield per ha"), **QTY)
    sown_on = models.DateField(null=True, blank=True, editable=False)
    harvested_on = models.DateField(null=True, blank=True, editable=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PLANNED, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class OperationType(VReference):
    kind = models.CharField(max_length=12, default="other",
                            choices=[("soil", _("Soil preparation")), ("sowing", _("Sowing / planting")),
                                     ("fertilising", _("Fertilising")), ("spraying", _("Crop protection")),
                                     ("irrigation", _("Irrigation")), ("weeding", _("Weeding")),
                                     ("harvest", _("Harvest")), ("other", _("Other"))])

    class Meta(VReference.Meta):
        constraints = [unique_code("farm_optype")]


class Operation(VModel):
    cycle = models.ForeignKey(CropCycle, on_delete=models.PROTECT, related_name="operations")
    type = models.ForeignKey(OperationType, on_delete=models.PROTECT, related_name="+")
    date = models.DateField()
    labour_hours = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    labour_cost = money("labour cost")
    machine_cost = money("machinery cost")
    operator = models.CharField(_("operator / certificate no."), max_length=120, blank=True)
    weather = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)


class InputUse(VModel):
    """Input applied in an operation (seed, fertiliser, pesticide), consumed from stock."""
    operation = models.ForeignKey(Operation, on_delete=models.CASCADE, related_name="inputs")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    quantity = models.DecimalField(**QTY)
    unit_cost = money("unit cost")
    preharvest_days = models.PositiveSmallIntegerField(_("pre-harvest interval (days)"), default=0)
    reentry_hours = models.PositiveSmallIntegerField(_("re-entry interval (hours)"), default=0)
    organic_allowed = models.BooleanField(_("allowed in organic farming"), default=True)


class HarvestLot(VModel):
    number = models.CharField(_("lot number"), max_length=40, blank=True, editable=False)
    cycle = models.ForeignKey(CropCycle, on_delete=models.PROTECT, related_name="lots")
    date = models.DateField()
    quantity = models.DecimalField(**QTY)
    grade = models.CharField(_("grade"), max_length=20, blank=True)
    moisture = models.DecimalField(_("moisture %"), max_digits=5, decimal_places=2, null=True, blank=True)
    product = models.ForeignKey("omni_products.Product", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", help_text=_("Put into stock as this product"))
    sold = models.DecimalField(**QTY, editable=False)
    revenue = money("revenue", editable=False)


class LotSale(VModel):
    lot = models.ForeignKey(HarvestLot, on_delete=models.PROTECT, related_name="sales")
    buyer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    quantity = models.DecimalField(**QTY)
    unit_price = money("unit price")
    invoice_number = models.CharField(max_length=40, blank=True, editable=False)
