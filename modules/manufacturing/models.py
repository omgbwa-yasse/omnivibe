"""Manufacturing (module 144): work centres, bills of materials and routings, manufacturing orders,
operations, component consumption, scrap, downtime, quality checks (HACCP), lots and cost price."""

from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money, unique_code

QTY = dict(max_digits=14, decimal_places=3, default=Decimal("0"))


class Workcenter(VReference):
    """Machine, line or workshop: hourly cost and daily opening time feed the cost price and the OEE."""

    hourly_cost = money("hourly cost")
    hours_per_day = models.DecimalField(
        _("opening hours per day"), max_digits=5, decimal_places=2, default=Decimal("8")
    )

    class Meta(VReference.Meta):
        constraints = [unique_code("mfg_workcenter")]


class DowntimeReason(VReference):
    planned = models.BooleanField(_("planned stop (excluded from availability)"), default=False)

    class Meta(VReference.Meta):
        constraints = [unique_code("mfg_downtime_reason")]


class ScrapReason(VReference):
    class Meta(VReference.Meta):
        constraints = [unique_code("mfg_scrap_reason")]


class ControlPoint(VReference):
    """Quality / HACCP critical control point: what is measured and its limits."""

    critical = models.BooleanField(_("critical control point (CCP)"), default=False)
    limits = models.CharField(_("critical limits"), max_length=200, blank=True)
    blocking = models.BooleanField(_("a failed check blocks the end of the order"), default=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("mfg_control_point")]


class Bom(VModel):
    """Bill of materials: what (and how much) is needed to make `quantity` of the product."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        ACTIVE = "active", _("Active")
        OBSOLETE = "obsolete", _("Obsolete")

    FINAL = ("obsolete",)
    code = models.CharField(_("code"), max_length=30)
    product = models.ForeignKey(
        "omni_products.Product", on_delete=models.PROTECT, related_name="+", verbose_name=_("finished product")
    )
    version = models.CharField(_("version"), max_length=10, default="1")
    quantity = models.DecimalField(_("quantity produced"), max_digits=14, decimal_places=3, default=Decimal("1"))
    notes = models.TextField(_("notes"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT, editable=False)

    class Meta:
        ordering = ["code"]
        constraints = [unique_code("mfg_bom")]

    def __str__(self) -> str:
        return f"{self.code} v{self.version}"


class BomLine(VModel):
    bom = models.ForeignKey(Bom, on_delete=models.CASCADE, related_name="lines")
    component = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    quantity = models.DecimalField(_("quantity"), **QTY)
    scrap_rate = models.DecimalField(_("expected loss %"), max_digits=5, decimal_places=2, default=Decimal("0"))
    sub_bom = models.ForeignKey(
        Bom,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("sub-assembly (its own BOM)"),
    )

    class Meta:
        ordering = ["id"]


class RoutingStep(VModel):
    """Operation of the routing: where and how long, for the BOM quantity."""

    bom = models.ForeignKey(Bom, on_delete=models.CASCADE, related_name="steps")
    sequence = models.PositiveIntegerField(_("sequence"), default=10)
    name = models.CharField(_("operation"), max_length=150)
    workcenter = models.ForeignKey(Workcenter, on_delete=models.PROTECT, related_name="+")
    minutes = models.DecimalField(
        _("minutes for the BOM quantity"), max_digits=10, decimal_places=2, default=Decimal("0")
    )
    setup_minutes = models.DecimalField(_("setup minutes"), max_digits=10, decimal_places=2, default=Decimal("0"))

    class Meta:
        ordering = ["sequence"]


class ManufacturingOrder(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        CONFIRMED = "confirmed", _("Confirmed")
        IN_PROGRESS = "in_progress", _("In progress")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("done", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    bom = models.ForeignKey(Bom, on_delete=models.PROTECT, related_name="orders")
    quantity = models.DecimalField(_("quantity to produce"), **QTY)
    planned_start = models.DateField(_("planned start"), null=True, blank=True)
    planned_end = models.DateField(_("planned end"), null=True, blank=True)
    origin = models.CharField(_("origin (customer order…)"), max_length=120, blank=True)
    produced_quantity = models.DecimalField(
        _("good quantity produced"), max_digits=14, decimal_places=3, default=Decimal("0"), editable=False
    )
    scrap_quantity = models.DecimalField(
        _("scrapped quantity"), max_digits=14, decimal_places=3, default=Decimal("0"), editable=False
    )
    planned_cost = money("planned cost", editable=False)
    material_cost = money("actual material cost", editable=False)
    labour_cost = money("actual operations cost", editable=False)
    unit_cost = money("actual unit cost price", editable=False)
    lot = models.ForeignKey(
        "omni_stock.Lot", null=True, blank=True, on_delete=models.PROTECT, related_name="+", editable=False
    )
    done_on = models.DateField(_("finished on"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["-id"]

    def __str__(self) -> str:
        return self.number or f"OF {self.pk}"


class OrderComponent(VModel):
    """Component to consume, computed from the BOM at confirmation; consumed at the end of the order."""

    order = models.ForeignKey(ManufacturingOrder, on_delete=models.CASCADE, related_name="components")
    component = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    planned_quantity = models.DecimalField(_("planned quantity"), **QTY)
    consumed_quantity = models.DecimalField(_("consumed quantity"), **QTY)
    lot = models.ForeignKey(
        "omni_stock.Lot",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("lot consumed (traceability)"),
    )
    unit_cost = money("unit cost", editable=False)


class WorkOrder(VModel):
    """One operation of a manufacturing order on a work centre."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        RUNNING = "running", _("Running")
        DONE = "done", _("Done")

    FINAL = ("done",)
    order = models.ForeignKey(ManufacturingOrder, on_delete=models.CASCADE, related_name="work_orders")
    sequence = models.PositiveIntegerField(_("sequence"), default=10)
    name = models.CharField(_("operation"), max_length=150)
    workcenter = models.ForeignKey(Workcenter, on_delete=models.PROTECT, related_name="work_orders")
    planned_minutes = models.DecimalField(
        _("planned minutes"), max_digits=10, decimal_places=2, default=Decimal("0"), editable=False
    )
    actual_minutes = models.DecimalField(_("actual minutes"), max_digits=10, decimal_places=2, default=Decimal("0"))
    good_quantity = models.DecimalField(_("good quantity"), **QTY)
    scrap_quantity = models.DecimalField(_("scrapped quantity"), **QTY)
    operator = models.CharField(_("operator"), max_length=120, blank=True)
    started_at = models.DateTimeField(_("started at"), null=True, blank=True, editable=False)
    finished_at = models.DateTimeField(_("finished at"), null=True, blank=True, editable=False)
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.PENDING, editable=False
    )

    class Meta:
        ordering = ["order_id", "sequence"]


class Downtime(VModel):
    workcenter = models.ForeignKey(Workcenter, on_delete=models.PROTECT, related_name="downtimes")
    work_order = models.ForeignKey(WorkOrder, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    reason = models.ForeignKey(DowntimeReason, on_delete=models.PROTECT, related_name="+")
    date = models.DateField(_("date"))
    minutes = models.DecimalField(_("minutes"), max_digits=10, decimal_places=2, default=Decimal("0"))
    notes = models.CharField(_("notes"), max_length=255, blank=True)

    class Meta:
        ordering = ["-date"]


class ScrapRecord(VModel):
    order = models.ForeignKey(ManufacturingOrder, on_delete=models.PROTECT, related_name="scraps")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    quantity = models.DecimalField(_("quantity"), **QTY)
    reason = models.ForeignKey(ScrapReason, on_delete=models.PROTECT, related_name="+")
    date = models.DateField(_("date"))
    stock_move_id = models.PositiveBigIntegerField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["-date"]


class QualityCheck(VModel):
    class Result(models.TextChoices):
        PASS = "pass", _("Compliant")
        FAIL = "fail", _("Non-compliant")

    order = models.ForeignKey(ManufacturingOrder, on_delete=models.CASCADE, related_name="checks")
    point = models.ForeignKey(ControlPoint, on_delete=models.PROTECT, related_name="+")
    measured = models.CharField(_("measured value"), max_length=100, blank=True)
    result = models.CharField(_("result"), max_length=4, choices=Result.choices, default=Result.PASS)
    corrective_action = models.TextField(_("corrective action"), blank=True)
    date = models.DateField(_("date"))

    class Meta:
        ordering = ["-date"]
