"""Models of module 77 (docs/06-classes.md). States change only through `services`."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, OmniReferenceModel, Unit

USER = settings.AUTH_USER_MODEL


class ServiceType(OmniReferenceModel):
    """T1 — the type carries the number prefix, the duration, the skill, the signature rule and the checklist."""
    class Kind(models.TextChoices):
        CORRECTIVE = "corrective", _("Corrective")
        PREVENTIVE = "preventive", _("Preventive")
        INSTALLATION = "installation", _("Installation")
        OTHER = "other", _("Other")

    prefix = models.CharField(max_length=6)
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.CORRECTIVE)
    duration_minutes = models.PositiveIntegerField(null=True, blank=True)
    skill = models.CharField(max_length=60, blank=True, help_text=_("Skill the technician must have"))
    requires_signature = models.BooleanField(default=True)
    checklist = models.JSONField(default=list, blank=True)
    hourly_rate = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True,
                                      help_text=_("Labour rate billed per hour (add-on field_service_billing)"))

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("intervention type")

    def in_use(self) -> bool:
        return self.interventions.exists()


class FailureReason(OmniReferenceModel):
    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("failed visit reason")

    def in_use(self) -> bool:
        return self.visits.exists()


class Technician(OmniModel):
    user = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    skills = models.JSONField(default=list, blank=True)
    color = models.CharField(max_length=7, blank=True, default="#2563eb")
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "user"], name="fs_technician_user")]

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class ServiceSite(OmniModel):
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="service_sites")
    name = models.CharField(max_length=200)
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=120, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    access_notes = models.TextField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    is_active = models.BooleanField(default=True)

    PERSONAL_FIELDS = ("address", "latitude", "longitude", "access_notes", "phone")

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(condition=Q(latitude__isnull=True) | Q(latitude__gte=-90, latitude__lte=90),
                                   name="fs_site_lat"),
            models.CheckConstraint(condition=Q(longitude__isnull=True) | Q(longitude__gte=-180, longitude__lte=180),
                                   name="fs_site_lng"),
        ]

    def __str__(self):
        return self.name


class Intervention(OmniModel):
    class Priority(models.TextChoices):
        LOW = "low", _("Low")
        NORMAL = "normal", _("Normal")
        HIGH = "high", _("High")
        URGENT = "urgent", _("Urgent")

    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        SCHEDULED = "scheduled", _("Scheduled")
        TRAVELLING = "travelling", _("On the way")
        ON_SITE = "on_site", _("On site")
        DONE = "done", _("Done")
        CLOSED = "closed", _("Validated")
        CANCELLED = "cancelled", _("Cancelled")

    ACTIVE = (Status.SCHEDULED, Status.TRAVELLING, Status.ON_SITE)
    OPEN = (Status.REQUESTED, *ACTIVE)
    PRIORITY_RANK = {"urgent": 0, "high": 1, "normal": 2, "low": 3}

    number = models.CharField(max_length=30)
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="interventions")
    site = models.ForeignKey(ServiceSite, on_delete=models.PROTECT, related_name="interventions")
    type = models.ForeignKey(ServiceType, on_delete=models.PROTECT, related_name="interventions")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    priority = models.CharField(max_length=7, choices=Priority.choices, default=Priority.NORMAL)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.REQUESTED)
    requester = models.ForeignKey(USER, null=True, on_delete=models.PROTECT, related_name="+")
    source = models.CharField(max_length=60, blank=True,
                              help_text=_("Module and object that asked, e.g. helpdesk.ticket:<id>"))
    technician = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                             help_text=_("Unit of the technician (unit-scoped rights)"))
    wanted_by = models.DateField(null=True, blank=True)
    scheduled_start = models.DateTimeField(null=True, blank=True)
    scheduled_end = models.DateTimeField(null=True, blank=True)
    travel_started_at = models.DateTimeField(null=True, blank=True)
    arrived_at = models.DateTimeField(null=True, blank=True)
    arrival_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    arrival_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    arrived_far = models.BooleanField(default=False)
    finished_at = models.DateTimeField(null=True, blank=True)
    report = models.TextField(blank=True)
    checklist_answers = models.JSONField(default=dict, blank=True)
    signed_by = models.CharField(max_length=120, blank=True)
    signature_image = models.TextField(blank=True)
    signed_at = models.DateTimeField(null=True, blank=True)
    customer_absent_reason = models.CharField(max_length=300, blank=True)
    report_hash = models.CharField(max_length=64, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    billable = models.BooleanField(default=True)
    travel_minutes = models.PositiveIntegerField(null=True, blank=True)
    work_minutes = models.PositiveIntegerField(null=True, blank=True)
    cancel_reason = models.TextField(blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    last_reminded_on = models.DateField(null=True, blank=True)
    invoice_ref = models.CharField(max_length=40, blank=True)          # add-on field_service_billing

    class Meta:
        ordering = ["scheduled_start", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], name="fs_intervention_number"),
            models.CheckConstraint(condition=Q(scheduled_end__isnull=True) | Q(scheduled_end__gt=F("scheduled_start")),
                                   name="fs_slot_order"),
            models.CheckConstraint(condition=~Q(status__in=["scheduled", "travelling", "on_site"])
                                   | Q(technician__isnull=False, scheduled_start__isnull=False),
                                   name="fs_active_has_slot"),
        ]
        indexes = [models.Index(fields=["entity", "status"]), models.Index(fields=["technician", "scheduled_start"])]

    def __str__(self):
        return f"{self.number} {self.title}"

    @property
    def is_open(self) -> bool:
        return self.status in self.OPEN


class InterventionPart(OmniModel):
    intervention = models.ForeignKey(Intervention, on_delete=models.CASCADE, related_name="parts")
    label = models.CharField(max_length=200)
    quantity = models.DecimalField(max_digits=12, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    product = models.ForeignKey("omni_products.Product", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")                       # add-on field_service_stock
    stock_moved = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at"]
        constraints = [models.CheckConstraint(condition=Q(quantity__gt=0), name="fs_part_qty"),
                       models.CheckConstraint(condition=Q(unit_cost__isnull=True) | Q(unit_cost__gte=0),
                                              name="fs_part_cost")]


class Visit(OmniModel):
    """History of the passages (first-time fix rate, R02)."""
    class Outcome(models.TextChoices):
        DONE = "done", _("Done")
        FAILED = "failed", _("Failed")

    intervention = models.ForeignKey(Intervention, on_delete=models.CASCADE, related_name="visits")
    technician = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    scheduled_start = models.DateTimeField(null=True, blank=True)
    outcome = models.CharField(max_length=6, choices=Outcome.choices)
    reason = models.ForeignKey(FailureReason, null=True, blank=True, on_delete=models.PROTECT, related_name="visits")
    comment = models.TextField(blank=True)
    at = models.DateTimeField()

    class Meta:
        ordering = ["at"]
