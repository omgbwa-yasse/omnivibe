"""Models of module 118 (docs/06-classes.md). States change only through `services`."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, OmniReferenceModel, Unit

USER = settings.AUTH_USER_MODEL


class AuditType(OmniReferenceModel):
    """T1 — the type carries the number prefix, the reference standard and the template work programme."""
    prefix = models.CharField(max_length=6)
    standard = models.CharField(max_length=120, blank=True)
    checklist = models.JSONField(default=list, blank=True, help_text=_("Template questions copied at start"))

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("audit type")

    def in_use(self) -> bool:
        return self.audits.exists()


class Risk(models.TextChoices):
    LOW = "low", _("Low")
    MEDIUM = "medium", _("Medium")
    HIGH = "high", _("High")
    CRITICAL = "critical", _("Critical")


RISK_RANK = {Risk.LOW: 1, Risk.MEDIUM: 2, Risk.HIGH: 3, Risk.CRITICAL: 4}


class AuditableArea(OmniReferenceModel):
    """The audit universe: a process, site or activity that can be audited, rated by risk."""
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    owner = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    risk = models.CharField(max_length=8, choices=Risk.choices, default=Risk.MEDIUM)
    cycle_months = models.PositiveIntegerField(null=True, blank=True)
    last_audit_on = models.DateField(null=True, blank=True)
    description = models.TextField(blank=True)

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("auditable area")

    def in_use(self) -> bool:
        return self.audits.exists()


class AuditPlan(OmniModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        APPROVED = "approved", _("Approved")

    year = models.PositiveIntegerField()
    title = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    approved_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approved_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-year"]
        constraints = [models.UniqueConstraint(fields=["entity", "year"], name="internal_audit_plan_year")]


class Audit(OmniModel):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        FIELDWORK = "fieldwork", _("Fieldwork")
        REPORTING = "reporting", _("Draft report")
        ISSUED = "issued", _("Report issued")
        CLOSED = "closed", _("Closed")
        CANCELLED = "cancelled", _("Cancelled")

    class Opinion(models.TextChoices):
        SATISFACTORY = "satisfactory", _("Satisfactory")
        NEEDS_IMPROVEMENT = "needs_improvement", _("Needs improvement")
        UNSATISFACTORY = "unsatisfactory", _("Unsatisfactory")

    number = models.CharField(max_length=40)
    plan = models.ForeignKey(AuditPlan, null=True, blank=True, on_delete=models.PROTECT, related_name="audits")
    type = models.ForeignKey(AuditType, on_delete=models.PROTECT, related_name="audits")
    area = models.ForeignKey(AuditableArea, null=True, blank=True, on_delete=models.PROTECT, related_name="audits")
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                             help_text=_("Audited unit (unit-scoped rights)"))
    title = models.CharField(max_length=200)
    objectives = models.TextField(blank=True)
    scope = models.TextField(blank=True)
    criteria = models.TextField(blank=True)
    lead = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    team = models.ManyToManyField(USER, blank=True, related_name="+")
    auditee = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    planned_start = models.DateField(null=True, blank=True)
    planned_end = models.DateField(null=True, blank=True)
    started_on = models.DateField(null=True, blank=True)
    drafted_on = models.DateField(null=True, blank=True)
    response_due_on = models.DateField(null=True, blank=True)
    issued_on = models.DateField(null=True, blank=True)
    closed_on = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PLANNED)
    opinion = models.CharField(max_length=18, choices=Opinion.choices, blank=True)
    conclusion = models.TextField(blank=True)
    cancel_reason = models.CharField(max_length=300, blank=True)
    last_reminder = models.DateField(null=True, blank=True)
    budget_hours = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)  # add-on audit_time

    ACTIVE = (Status.PLANNED, Status.FIELDWORK, Status.REPORTING, Status.ISSUED)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], name="internal_audit_number")]
        indexes = [models.Index(fields=["entity", "status"])]

    def __str__(self):
        return f"{self.number} {self.title}"

    def in_team(self, user) -> bool:
        return self.lead_id == user.pk or self.team.filter(pk=user.pk).exists()


class ChecklistItem(OmniModel):
    """F06 — one test of the work programme (working paper, RG11)."""
    class Result(models.TextChoices):
        PENDING = "pending", _("To do")
        CONFORM = "conform", _("Conform")
        NONCONFORM = "nonconform", _("Nonconform")
        OBSERVATION = "observation", _("Observation")
        NA = "na", _("Not applicable")

    audit = models.ForeignKey(Audit, on_delete=models.CASCADE, related_name="checks")
    order = models.PositiveIntegerField(default=0)
    question = models.CharField(max_length=500)
    reference = models.CharField(max_length=120, blank=True)
    result = models.CharField(max_length=12, choices=Result.choices, default=Result.PENDING)
    notes = models.TextField(blank=True)
    tested_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    tested_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["order", "created_at"]


class Finding(OmniModel):
    class Severity(models.TextChoices):
        MAJOR = "major", _("Major")
        MINOR = "minor", _("Minor")
        OBSERVATION = "observation", _("Observation")
        OPPORTUNITY = "opportunity", _("Opportunity for improvement")

    RATED = (Severity.MAJOR, Severity.MINOR)

    audit = models.ForeignKey(Audit, on_delete=models.CASCADE, related_name="findings")
    ref = models.CharField(max_length=8)
    title = models.CharField(max_length=200)
    condition = models.TextField(blank=True)
    criteria = models.TextField(blank=True)
    cause = models.TextField(blank=True)
    effect = models.TextField(blank=True)
    severity = models.CharField(max_length=12, choices=Severity.choices, default=Severity.MINOR)
    recommendation = models.TextField(blank=True)
    test_item = models.ForeignKey(ChecklistItem, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="findings")
    agreed = models.BooleanField(null=True, blank=True)
    response = models.TextField(blank=True)
    response_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    response_at = models.DateTimeField(null=True, blank=True)
    nc_reference = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [models.UniqueConstraint(fields=["audit", "ref"], name="internal_audit_finding_ref")]


class AuditAction(OmniModel):
    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        IMPLEMENTED = "implemented", _("Implemented")
        VERIFIED = "verified", _("Verified")

    finding = models.ForeignKey(Finding, on_delete=models.CASCADE, related_name="actions")
    description = models.TextField()
    owner = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    due_on = models.DateField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN)
    implemented_on = models.DateField(null=True, blank=True)
    evidence = models.TextField(blank=True)
    verified_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    verified_on = models.DateField(null=True, blank=True)
    review_note = models.TextField(blank=True)
    last_reminder = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["due_on", "created_at"]
        indexes = [models.Index(fields=["entity", "status", "due_on"])]
        constraints = [models.CheckConstraint(
            condition=~Q(status="verified") | Q(verified_on__isnull=False), name="internal_audit_verified_has_date")]


class AuditNote(OmniModel):
    """F10 — journal of the engagement."""
    audit = models.ForeignKey(Audit, on_delete=models.CASCADE, related_name="notes")
    author = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    at = models.DateTimeField()
    text = models.TextField()
    automatic = models.BooleanField(default=False)

    class Meta:
        ordering = ["-at"]


# ── Add-ons (docs/01-cadrage.md §6) ─────────────────────────────────────────────────────────


class AuditDocument(OmniModel):
    """Add-on audit_documents — supporting evidence of an engagement (T12: private storage, served by the API)."""
    audit = models.ForeignKey(Audit, on_delete=models.CASCADE, related_name="documents")
    finding = models.ForeignKey(Finding, null=True, blank=True, on_delete=models.SET_NULL, related_name="documents")
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to="internal_audit/%Y/%m/")
    size = models.PositiveIntegerField(default=0)
    content_type = models.CharField(max_length=100, blank=True)
    uploaded_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-created_at"]


class RiskItem(OmniModel):
    """Add-on audit_risk_register — one risk of the map (likelihood × impact, before and after controls)."""
    class Treatment(models.TextChoices):
        REDUCE = "reduce", _("Reduce")
        ACCEPT = "accept", _("Accept")
        TRANSFER = "transfer", _("Transfer")
        AVOID = "avoid", _("Avoid")

    code = models.CharField(max_length=20)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    area = models.ForeignKey(AuditableArea, null=True, blank=True, on_delete=models.SET_NULL, related_name="risks")
    owner = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    likelihood = models.PositiveSmallIntegerField(default=3)
    impact = models.PositiveSmallIntegerField(default=3)
    controls = models.TextField(_("key controls"), blank=True)
    residual_likelihood = models.PositiveSmallIntegerField(default=3)
    residual_impact = models.PositiveSmallIntegerField(default=3)
    treatment = models.CharField(max_length=10, choices=Treatment.choices, default=Treatment.REDUCE)
    assessed_on = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["code"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "code"], name="internal_audit_risk_code"),
            models.CheckConstraint(condition=Q(likelihood__range=(1, 5), impact__range=(1, 5),
                                               residual_likelihood__range=(1, 5), residual_impact__range=(1, 5)),
                                   name="internal_audit_risk_scale"),
        ]

    @property
    def score(self) -> int:
        return self.likelihood * self.impact

    @property
    def residual_score(self) -> int:
        return self.residual_likelihood * self.residual_impact


class CommitteeMeeting(OmniModel):
    """Add-on audit_committee — a meeting of the audit committee: agenda, reports presented, minutes."""
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        HELD = "held", _("Held")

    date = models.DateField()
    title = models.CharField(max_length=200)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.PLANNED)
    attendees = models.TextField(blank=True)
    agenda = models.TextField(blank=True)
    audits = models.ManyToManyField(Audit, blank=True, related_name="committee_meetings")
    minutes = models.TextField(blank=True)
    decisions = models.TextField(blank=True)

    class Meta:
        ordering = ["-date"]


class TimeEntry(OmniModel):
    """Add-on audit_time — hours an auditor spent on an engagement, compared with its budget."""
    class Activity(models.TextChoices):
        PLANNING = "planning", _("Planning")
        FIELDWORK = "fieldwork", _("Fieldwork")
        REPORTING = "reporting", _("Reporting")
        FOLLOWUP = "followup", _("Follow-up")
        OTHER = "other", _("Other")

    audit = models.ForeignKey(Audit, on_delete=models.CASCADE, related_name="time_entries")
    auditor = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    date = models.DateField()
    hours = models.DecimalField(max_digits=5, decimal_places=2)
    activity = models.CharField(max_length=10, choices=Activity.choices, default=Activity.FIELDWORK)
    note = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        constraints = [models.CheckConstraint(condition=Q(hours__gt=0, hours__lte=24),
                                              name="internal_audit_time_hours")]
