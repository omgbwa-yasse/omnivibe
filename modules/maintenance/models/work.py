"""SD05–SD07: requests, work orders, task lists, plans (docs/05-etats.md for the states)."""
from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

from omni.core.models import OmniModel, Unit

from .assets import MONEY, Equipment, Location, Meter, SparePart
from .reference import FailureCause, FailureMode, Remedy


class TaskList(OmniModel):
    """Gamme: reusable list of operations."""
    name = models.CharField(_("name"), max_length=200)
    estimated_minutes = models.PositiveIntegerField(_("estimated duration (min)"), default=0)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("task list")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class TaskListStep(OmniModel):
    task_list = models.ForeignKey(TaskList, on_delete=models.CASCADE, related_name="steps")
    order = models.PositiveIntegerField(default=0)
    label = models.CharField(_("operation"), max_length=300)
    mandatory = models.BooleanField(_("mandatory"), default=True)
    expects_measure = models.BooleanField(_("expects a measure"), default=False)

    class Meta:
        ordering = ["order", "created_at"]


class MaintenancePlan(OmniModel):
    class Kind(models.TextChoices):
        PREVENTIVE = "preventive", _("Preventive")
        REGULATORY = "regulatory", _("Regulatory inspection")

    class Trigger(models.TextChoices):
        CALENDAR = "calendar", _("Calendar")
        METER = "meter", _("Meter")
        BOTH = "both", _("Calendar or meter, whichever first")

    name = models.CharField(_("name"), max_length=200)
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices, default=Kind.PREVENTIVE)
    equipment = models.ForeignKey(Equipment, on_delete=models.PROTECT, related_name="plans")
    task_list = models.ForeignKey(TaskList, null=True, blank=True, on_delete=models.PROTECT, related_name="plans")
    trigger = models.CharField(_("trigger"), max_length=10, choices=Trigger.choices, default=Trigger.CALENDAR)
    interval_days = models.PositiveIntegerField(_("interval (days)"), null=True, blank=True)
    meter = models.ForeignKey(Meter, null=True, blank=True, on_delete=models.PROTECT, related_name="plans")
    interval_value = models.DecimalField(_("meter interval"), max_digits=14, decimal_places=2, null=True, blank=True)
    lead_days = models.PositiveIntegerField(_("lead days"), null=True, blank=True,
                                            help_text=_("Empty = module setting P07"))
    stops_equipment = models.BooleanField(_("stops the equipment"), default=False)
    inspection_body = models.CharField(_("inspection body"), max_length=200, blank=True)
    last_done_on = models.DateField(_("last done on"), null=True, blank=True)
    last_done_value = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    next_due_on = models.DateField(_("next due on"), null=True, blank=True, editable=False)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("maintenance plan")
        ordering = ["next_due_on", "name"]
        indexes = [models.Index(fields=["entity", "is_active", "next_due_on"])]

    def __str__(self) -> str:
        return self.name

    @property
    def uses_calendar(self) -> bool:
        return self.trigger in (self.Trigger.CALENDAR, self.Trigger.BOTH)

    @property
    def uses_meter(self) -> bool:
        return self.trigger in (self.Trigger.METER, self.Trigger.BOTH)

    @property
    def next_due_value(self) -> Decimal | None:
        if not self.uses_meter or self.interval_value is None:
            return None
        return (self.last_done_value or Decimal(0)) + self.interval_value


class WorkOrder(OmniModel):
    class Kind(models.TextChoices):
        CORRECTIVE = "corrective", _("Corrective")
        PREVENTIVE = "preventive", _("Preventive")
        REGULATORY = "regulatory", _("Regulatory inspection")
        IMPROVEMENT = "improvement", _("Improvement")

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PLANNED = "planned", _("Planned")
        IN_PROGRESS = "in_progress", _("In progress")
        ON_HOLD = "on_hold", _("On hold")
        DONE = "done", _("Done")
        VALIDATED = "validated", _("Validated")
        CANCELLED = "cancelled", pgettext_lazy("work order status", "Cancelled")

    class Priority(models.TextChoices):
        LOW = "low", _("Low")
        NORMAL = "normal", _("Normal")
        HIGH = "high", _("High")
        URGENT = "urgent", _("Urgent")

    class InspectionResult(models.TextChoices):
        COMPLIANT = "compliant", _("Compliant")
        NON_COMPLIANT = "non_compliant", _("Non-compliant")

    OPEN = (Status.DRAFT, Status.PLANNED, Status.IN_PROGRESS, Status.ON_HOLD)
    CLOSED_DONE = (Status.DONE, Status.VALIDATED)

    number = models.CharField(_("number"), max_length=40, editable=False)
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices, default=Kind.CORRECTIVE)
    title = models.CharField(_("title"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    equipment = models.ForeignKey(Equipment, null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="work_orders", verbose_name=_("equipment"))
    location = models.ForeignKey(Location, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    plan = models.ForeignKey(MaintenancePlan, null=True, blank=True, on_delete=models.PROTECT,
                             related_name="work_orders", editable=False)
    priority = models.CharField(_("priority"), max_length=8, choices=Priority.choices, default=Priority.NORMAL)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    due_on = models.DateField(_("due on"), null=True, blank=True)
    planned_start = models.DateTimeField(_("planned start"), null=True, blank=True)
    technician = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="maintenance_work_orders", verbose_name=_("technician"))
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("team"))
    stops_equipment = models.BooleanField(_("stops the equipment"), default=False)
    started_at = models.DateTimeField(null=True, blank=True, editable=False)
    finished_at = models.DateTimeField(null=True, blank=True, editable=False)
    downtime_minutes = models.PositiveIntegerField(_("downtime (min)"), null=True, blank=True)
    report = models.TextField(_("report"), blank=True)
    failure_mode = models.ForeignKey(FailureMode, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="work_orders")
    failure_cause = models.ForeignKey(FailureCause, null=True, blank=True, on_delete=models.PROTECT,
                                      related_name="work_orders")
    remedy = models.ForeignKey(Remedy, null=True, blank=True, on_delete=models.PROTECT, related_name="work_orders")
    external_cost = models.DecimalField(_("subcontracting cost"), default=0, **MONEY)
    contractor = models.CharField(_("contractor"), max_length=200, blank=True)
    inspection_result = models.CharField(max_length=14, choices=InspectionResult.choices, blank=True)
    certificate_ref = models.CharField(_("certificate number"), max_length=100, blank=True)
    hold_reason = models.CharField(max_length=300, blank=True, editable=False)
    cancel_reason = models.TextField(blank=True, editable=False)
    reopen_reason = models.TextField(blank=True, editable=False)
    validated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+", editable=False)
    validated_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("work order")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], name="maint_wo_uniq_number"),
            models.CheckConstraint(condition=~Q(status="cancelled") | ~Q(cancel_reason=""),
                                   name="maint_wo_cancelled_has_reason"),
        ]
        indexes = [models.Index(fields=["entity", "status"]), models.Index(fields=["entity", "technician", "status"]),
                   models.Index(fields=["plan", "status"])]

    def __str__(self) -> str:
        return f"{self.number} {self.title}"

    @property
    def is_open(self) -> bool:
        return self.status in self.OPEN

    @property
    def overdue(self) -> bool:
        return bool(self.due_on and self.is_open and self.due_on < timezone.localdate())


class MaintenanceRequest(OmniModel):
    class Urgency(models.TextChoices):
        LOW = "low", _("Low")
        NORMAL = "normal", _("Normal")
        HIGH = "high", _("High")
        STOPPED = "stopped", _("Equipment stopped")

    class Detection(models.TextChoices):
        OPERATION = "operation", _("During operation")
        INSPECTION = "inspection", _("During an inspection")
        MAINTENANCE = "maintenance", _("During maintenance")
        ALARM = "alarm", _("Alarm / monitoring")
        OTHER = "other", _("Other")

    class Status(models.TextChoices):
        NEW = "new", _("New")
        CONVERTED = "converted", _("Converted to a work order")
        REJECTED = "rejected", _("Rejected")

    number = models.CharField(_("number"), max_length=40, editable=False)
    equipment = models.ForeignKey(Equipment, null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="requests", verbose_name=_("equipment"))
    location = models.ForeignKey(Location, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    description = models.TextField(_("description"))
    urgency = models.CharField(_("urgency"), max_length=8, choices=Urgency.choices, default=Urgency.NORMAL)
    detection = models.CharField(_("detection"), max_length=12, choices=Detection.choices, default=Detection.OPERATION)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.NEW, editable=False)
    reject_reason = models.TextField(blank=True, editable=False)
    work_order = models.OneToOneField(WorkOrder, null=True, blank=True, on_delete=models.PROTECT,
                                      related_name="request", editable=False)

    class Meta:
        verbose_name = _("maintenance request")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], name="maint_request_uniq_number"),
            models.CheckConstraint(condition=~Q(status="rejected") | ~Q(reject_reason=""),
                                   name="maint_request_rejected_has_reason"),
        ]

    def __str__(self) -> str:
        return self.number


class WorkOrderOperation(OmniModel):
    work_order = models.ForeignKey(WorkOrder, on_delete=models.CASCADE, related_name="operations")
    order = models.PositiveIntegerField(default=0)
    label = models.CharField(_("operation"), max_length=300)
    mandatory = models.BooleanField(default=True)
    expects_measure = models.BooleanField(default=False)
    done = models.BooleanField(default=False)
    measure = models.CharField(max_length=60, blank=True)
    result_note = models.CharField(max_length=300, blank=True)
    done_at = models.DateTimeField(null=True, blank=True)
    task_id = models.UUIDField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["order", "created_at"]


class LaborEntry(OmniModel):
    work_order = models.ForeignKey(WorkOrder, on_delete=models.CASCADE, related_name="labor")
    technician = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    work_date = models.DateField()
    minutes = models.PositiveIntegerField()
    hourly_rate = models.DecimalField(**MONEY)

    class Meta:
        ordering = ["work_date"]
        constraints = [models.CheckConstraint(condition=Q(minutes__gt=0), name="maint_labor_positive")]

    @property
    def cost(self) -> Decimal:
        return (Decimal(self.minutes) / 60 * self.hourly_rate).quantize(Decimal("0.01"))


class PartUsage(OmniModel):
    work_order = models.ForeignKey(WorkOrder, on_delete=models.CASCADE, related_name="part_usages")
    part = models.ForeignKey(SparePart, on_delete=models.PROTECT, related_name="usages")
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_cost = models.DecimalField(**MONEY)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(quantity__gt=0), name="maint_part_usage_positive")]

    @property
    def cost(self) -> Decimal:
        return (self.quantity * self.unit_cost).quantize(Decimal("0.01"))
