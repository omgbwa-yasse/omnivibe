"""Models of module 38 (docs/06-classes.md). States change only through `services`."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, OmniReferenceModel, Unit

USER = settings.AUTH_USER_MODEL


class Severity(models.TextChoices):
    MINOR = "minor", _("Minor")
    MAJOR = "major", _("Major")
    CRITICAL = "critical", _("Critical")


SEVERITY_RANK = {Severity.MINOR: 1, Severity.MAJOR: 2, Severity.CRITICAL: 3}


class NcCategory(OmniReferenceModel):
    default_severity = models.CharField(max_length=10, choices=Severity.choices, default=Severity.MINOR)

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("non-conformity category")

    def in_use(self) -> bool:
        return self.nonconformities.exists()


class Process(OmniModel):
    """§4.4 — a process of the QMS map, with its owner (pilote)."""
    class Kind(models.TextChoices):
        MANAGEMENT = "management", _("Management")
        REALISATION = "realisation", _("Realisation")
        SUPPORT = "support", _("Support")

    code = models.CharField(max_length=20)
    name = models.CharField(max_length=200)
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.REALISATION)
    owner = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    purpose = models.TextField(blank=True)
    inputs = models.TextField(blank=True)
    outputs = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["kind", "code"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="quality_process_code")]

    def __str__(self):
        return f"{self.code} {self.name}"


class QualityObjective(OmniModel):
    """§6.2 — measurable target of a process."""
    class Direction(models.TextChoices):
        UP = "up", _("At least")
        DOWN = "down", _("At most")

    class Frequency(models.TextChoices):
        MONTHLY = "monthly", _("Monthly")
        QUARTERLY = "quarterly", _("Quarterly")
        YEARLY = "yearly", _("Yearly")

    process = models.ForeignKey(Process, on_delete=models.PROTECT, related_name="objectives")
    title = models.CharField(max_length=200)
    unit_label = models.CharField(max_length=30, blank=True, help_text="%, jours, €…")
    direction = models.CharField(max_length=4, choices=Direction.choices, default=Direction.UP)
    target = models.DecimalField(max_digits=14, decimal_places=4)
    frequency = models.CharField(max_length=10, choices=Frequency.choices, default=Frequency.MONTHLY)
    due_on = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["process__code", "title"]

    def __str__(self):
        return self.title

    def achieved(self, value) -> bool | None:
        """RG11."""
        if value is None:
            return None
        return value >= self.target if self.direction == self.Direction.UP else value <= self.target


class ObjectiveMeasurement(OmniModel):
    objective = models.ForeignKey(QualityObjective, on_delete=models.CASCADE, related_name="measurements")
    period_end = models.DateField()
    value = models.DecimalField(max_digits=14, decimal_places=4)
    comment = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["-period_end"]
        constraints = [models.UniqueConstraint(fields=["objective", "period_end"], name="quality_measure_period")]


class NonConformity(OmniModel):
    """§10.2 — non-conformity or customer complaint."""
    class Source(models.TextChoices):
        INTERNAL = "internal", _("Internal")
        CUSTOMER = "customer", _("Customer complaint")
        SUPPLIER = "supplier", _("Supplier")
        AUDIT = "audit", _("Audit")
        OTHER = "other", _("Other")

    class Status(models.TextChoices):
        DECLARED = "declared", _("Declared")
        ANALYSIS = "analysis", _("Under analysis")
        IN_TREATMENT = "in_treatment", _("In treatment")
        TO_VERIFY = "to_verify", _("To verify")
        CLOSED = "closed", _("Closed")
        CANCELLED = "cancelled", _("Cancelled")

    class Disposition(models.TextChoices):
        NONE = "", _("None")
        REWORK = "rework", _("Rework")
        CONCESSION = "concession", _("Concession")
        SCRAP = "scrap", _("Scrap")
        RETURN = "return", _("Return to supplier")

    class Method(models.TextChoices):
        NONE = "", _("None")
        FIVE_WHYS = "5whys", _("5 whys")
        ISHIKAWA = "ishikawa", _("Ishikawa (5M)")
        OTHER = "other", _("Other")

    CAUSES_5M = ("method", "machine", "manpower", "material", "environment", "measurement")
    OPEN = (Status.DECLARED, Status.ANALYSIS, Status.IN_TREATMENT, Status.TO_VERIFY)

    number = models.CharField(max_length=30)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.INTERNAL)
    source_ref = models.CharField(max_length=100, blank=True, help_text=_("e.g. audit finding id (module 118)"))
    category = models.ForeignKey(NcCategory, null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="nonconformities")
    process = models.ForeignKey(Process, null=True, blank=True, on_delete=models.PROTECT,
                                related_name="nonconformities")
    severity = models.CharField(max_length=10, choices=Severity.choices, default=Severity.MINOR)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DECLARED)
    detected_on = models.DateField()
    reporter = models.ForeignKey(USER, null=True, on_delete=models.PROTECT, related_name="+")
    owner = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    customer = models.CharField(max_length=200, blank=True)
    customer_response = models.TextField(blank=True)
    correction = models.TextField(blank=True)
    disposition = models.CharField(max_length=10, choices=Disposition.choices, default=Disposition.NONE, blank=True)
    analysis_method = models.CharField(max_length=10, choices=Method.choices, default=Method.NONE, blank=True)
    causes_5m = models.JSONField(default=list, blank=True)
    root_cause = models.TextField(blank=True)
    cost = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    cancel_reason = models.TextField(blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], name="quality_nc_number"),
            models.CheckConstraint(condition=Q(cost__isnull=True) | Q(cost__gte=0), name="quality_nc_cost_pos"),
        ]
        indexes = [models.Index(fields=["entity", "status"])]

    def __str__(self):
        return f"{self.number} {self.title}"

    @property
    def is_open(self) -> bool:
        return self.status in self.OPEN


class Action(OmniModel):
    """§10.2.1 c), §10.3 — corrective, preventive or improvement action."""
    class Kind(models.TextChoices):
        CORRECTIVE = "corrective", _("Corrective")
        PREVENTIVE = "preventive", _("Preventive")
        IMPROVEMENT = "improvement", _("Improvement")

    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        IN_PROGRESS = "in_progress", _("In progress")
        DONE = "done", _("Done")
        VERIFIED = "verified", _("Verified")
        CANCELLED = "cancelled", _("Cancelled")

    OPEN = (Status.PLANNED, Status.IN_PROGRESS)

    number = models.CharField(max_length=30)
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.CORRECTIVE)
    nonconformity = models.ForeignKey(NonConformity, null=True, blank=True, on_delete=models.PROTECT,
                                      related_name="actions")
    process = models.ForeignKey(Process, null=True, blank=True, on_delete=models.PROTECT, related_name="actions")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    due_on = models.DateField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PLANNED)
    result = models.TextField(blank=True)
    done_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    verified_at = models.DateTimeField(null=True, blank=True)
    effective = models.BooleanField(null=True, blank=True)
    verification_comment = models.TextField(blank=True)
    cancel_reason = models.TextField(blank=True)
    task_id = models.UUIDField(null=True, blank=True)
    last_reminded_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["due_on", "number"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], name="quality_action_number"),
            models.CheckConstraint(condition=~Q(kind="corrective") | Q(nonconformity__isnull=False),
                                   name="quality_corrective_has_nc"),
        ]

    def __str__(self):
        return f"{self.number} {self.title}"


class ManagementReview(OmniModel):
    """§9.3 — management review; `inputs` are computed and frozen when the review is held (RG10)."""
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        HELD = "held", _("Held")

    title = models.CharField(max_length=200)
    held_on = models.DateField()
    period_start = models.DateField()
    period_end = models.DateField()
    participants = models.TextField(blank=True)
    status = models.CharField(max_length=5, choices=Status.choices, default=Status.DRAFT)
    inputs = models.JSONField(default=dict, blank=True)
    conclusions = models.TextField(blank=True)

    class Meta:
        ordering = ["-held_on"]
        constraints = [models.CheckConstraint(condition=Q(period_end__gte=models.F("period_start")),
                                              name="quality_review_period")]

    def __str__(self):
        return self.title


class ReviewDecision(OmniModel):
    review = models.ForeignKey(ManagementReview, on_delete=models.CASCADE, related_name="decisions")
    text = models.TextField()
    action = models.OneToOneField(Action, null=True, blank=True, on_delete=models.PROTECT, related_name="decision")

    class Meta:
        ordering = ["created_at"]
