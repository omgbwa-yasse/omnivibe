"""Models of module 125 (docs/06-classes.md). States change only through `services`."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, OmniReferenceModel, Unit

USER = settings.AUTH_USER_MODEL


class DataCategory(OmniReferenceModel):
    sensitive = models.BooleanField(default=False, help_text=_("Special category (health, biometrics, opinions…)"))

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("data category")

    def in_use(self) -> bool:
        return self.processings.exists() or self.breaches.exists()


class LegalBasis(models.TextChoices):
    CONSENT = "consent", _("Consent")
    CONTRACT = "contract", _("Contract")
    LEGAL_OBLIGATION = "legal_obligation", _("Legal obligation")
    VITAL_INTEREST = "vital_interest", _("Vital interests")
    PUBLIC_TASK = "public_task", _("Public task")
    LEGITIMATE_INTEREST = "legitimate_interest", _("Legitimate interests")


class Processing(OmniModel):
    """F02 — an entry of the record of processing activities (GDPR art. 30)."""
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        ACTIVE = "active", _("Active")
        RETIRED = "retired", _("Retired")

    number = models.CharField(max_length=20)
    name = models.CharField(max_length=200)
    purpose = models.TextField(blank=True)
    legal_basis = models.CharField(max_length=20, choices=LegalBasis.choices)
    legitimate_interest = models.TextField(blank=True)
    data_categories = models.ManyToManyField(DataCategory, blank=True, related_name="processings")
    subjects = models.CharField(max_length=300, blank=True, help_text=_("Categories of data subjects"))
    recipients = models.TextField(blank=True)
    processors = models.TextField(blank=True)
    transfer_countries = models.CharField(max_length=300, blank=True)
    transfer_safeguard = models.CharField(max_length=300, blank=True)
    retention = models.CharField(max_length=300, blank=True)
    security_measures = models.TextField(blank=True)
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    owner = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    dpia_required = models.BooleanField(default=False)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.DRAFT)
    activated_on = models.DateField(null=True, blank=True)
    next_review_on = models.DateField(null=True, blank=True)
    retired_reason = models.CharField(max_length=300, blank=True)
    last_reminder = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["number"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], name="privacy_processing_number")]

    def __str__(self):
        return f"{self.number} {self.name}"

    def has_sensitive(self) -> bool:
        return self.data_categories.filter(sensitive=True).exists()


class Level(models.TextChoices):
    LOW = "low", _("Low")
    MEDIUM = "medium", _("Medium")
    HIGH = "high", _("High")


class ImpactAssessment(OmniModel):
    """F04 — data protection impact assessment (GDPR art. 35)."""
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SUBMITTED = "submitted", _("Submitted")
        VALIDATED = "validated", _("Validated")

    processing = models.ForeignKey(Processing, on_delete=models.CASCADE, related_name="assessments")
    version = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    necessity = models.TextField(blank=True)
    risks = models.TextField(blank=True)
    measures = models.TextField(blank=True)
    residual_risk = models.CharField(max_length=6, choices=Level.choices, blank=True)
    prior_consultation = models.BooleanField(default=False)
    author = models.ForeignKey(USER, null=True, on_delete=models.SET_NULL, related_name="+")
    reviewed_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_note = models.TextField(blank=True)

    class Meta:
        ordering = ["-version"]
        constraints = [models.UniqueConstraint(fields=["processing", "version"], name="privacy_dpia_version")]


class SubjectRequest(OmniModel):
    """F05–F08 — a request of a data subject (GDPR art. 12–22)."""
    class Kind(models.TextChoices):
        ACCESS = "access", _("Access")
        RECTIFICATION = "rectification", _("Rectification")
        ERASURE = "erasure", _("Erasure")
        RESTRICTION = "restriction", _("Restriction")
        PORTABILITY = "portability", _("Portability")
        OBJECTION = "objection", _("Objection")
        WITHDRAWAL = "withdrawal", _("Consent withdrawal")

    class Status(models.TextChoices):
        RECEIVED = "received", _("Received")
        IN_PROGRESS = "in_progress", _("In progress")
        ANSWERED = "answered", _("Answered")
        REJECTED = "rejected", _("Rejected")
        CLOSED = "closed", _("Closed")

    NO_IDENTITY = (Kind.OBJECTION, Kind.WITHDRAWAL)
    OPEN = (Status.RECEIVED, Status.IN_PROGRESS)

    number = models.CharField(max_length=40)
    kind = models.CharField(max_length=14, choices=Kind.choices)
    requester_name = models.CharField(max_length=200, blank=True)
    requester_contact = models.CharField(max_length=200, blank=True)
    channel = models.CharField(max_length=40, blank=True)
    description = models.TextField(blank=True)
    received_on = models.DateField()
    due_on = models.DateField()
    extended_on = models.DateField(null=True, blank=True)
    extension_reason = models.TextField(blank=True)
    identity_verified_at = models.DateTimeField(null=True, blank=True)
    identity_verified_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    identity_method = models.CharField(max_length=200, blank=True)
    handler = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.RECEIVED)
    response = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)
    answered_on = models.DateField(null=True, blank=True)
    closed_on = models.DateField(null=True, blank=True)
    processings = models.ManyToManyField(Processing, blank=True, related_name="requests")
    purged = models.BooleanField(default=False)
    last_reminder = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-received_on", "-created_at"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], name="privacy_request_number")]
        indexes = [models.Index(fields=["entity", "status", "due_on"])]

    def __str__(self):
        return self.number


class Breach(OmniModel):
    """F09–F10 — a personal data breach (GDPR art. 33–34), documented even when not notified."""
    class Risk(models.TextChoices):
        UNASSESSED = "unassessed", _("Not assessed")
        NONE = "none", _("Unlikely to result in a risk")
        RISK = "risk", _("Risk")
        HIGH = "high", _("High risk")

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        ASSESSED = "assessed", _("Assessed")
        CLOSED = "closed", _("Closed")

    NATURES = ("confidentiality", "integrity", "availability")

    number = models.CharField(max_length=40)
    title = models.CharField(max_length=200)
    description = models.TextField()
    discovered_at = models.DateTimeField()
    declared_by = models.ForeignKey(USER, null=True, on_delete=models.SET_NULL, related_name="+")
    nature = models.JSONField(default=list, blank=True)
    data_categories = models.ManyToManyField(DataCategory, blank=True, related_name="breaches")
    subjects_count = models.PositiveIntegerField(null=True, blank=True)
    consequences = models.TextField(blank=True)
    measures = models.TextField(blank=True)
    risk = models.CharField(max_length=10, choices=Risk.choices, default=Risk.UNASSESSED)
    notify_deadline = models.DateTimeField()
    authority_notified_at = models.DateTimeField(null=True, blank=True)
    authority_reference = models.CharField(max_length=100, blank=True)
    late_reason = models.TextField(blank=True)
    subjects_notified_at = models.DateTimeField(null=True, blank=True)
    subjects_exemption = models.TextField(blank=True)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.OPEN)
    processings = models.ManyToManyField(Processing, blank=True, related_name="breaches")
    closed_at = models.DateTimeField(null=True, blank=True)
    last_reminder = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-discovered_at"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], name="privacy_breach_number")]

    def __str__(self):
        return f"{self.number} {self.title}"


class PrivacyNote(OmniModel):
    """Journal of a request or a breach."""
    request = models.ForeignKey(SubjectRequest, null=True, blank=True, on_delete=models.CASCADE, related_name="notes")
    breach = models.ForeignKey(Breach, null=True, blank=True, on_delete=models.CASCADE, related_name="notes")
    author = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    at = models.DateTimeField()
    text = models.TextField()
    automatic = models.BooleanField(default=False)

    class Meta:
        ordering = ["-at"]
