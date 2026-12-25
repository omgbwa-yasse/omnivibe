"""Models of module 128 Santé et sécurité au travail (docs/06-classes.md).

SD01 sites and zones, SD02 hazards and risk assessment (document unique), SD03 incidents and investigation,
SD04 declaration, SD05 corrective and preventive actions, SD06 PPE, SD07 inspections, SD08 work permits.
"""
from __future__ import annotations

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from modules.hr.models import Employee
from omni.core.models import OmniModel, Unit

USER = settings.AUTH_USER_MODEL
SCALE = [MinValueValidator(1), MaxValueValidator(4)]


def _code_unique(name: str) -> list[models.UniqueConstraint]:
    return [models.UniqueConstraint(fields=["entity", "code"], name=f"ohs_{name}_code_unique")]


class ReferenceModel(OmniModel):
    """Code unique in the entity (RG01); archived instead of deleted once used (T6)."""
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    is_system = models.BooleanField(_("delivered by default"), default=False, editable=False)
    is_active = models.BooleanField(_("active"), default=True)
    order = models.PositiveSmallIntegerField(_("order"), default=0)

    class Meta:
        abstract = True
        ordering = ["order", "name"]

    def __str__(self) -> str:
        return self.name


# ── SD01 Sites and zones ────────────────────────────────────────────────────────────────────
class Site(ReferenceModel):
    """H1 — a work site attached to an organisation unit."""
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    address = models.CharField(_("address"), max_length=255, blank=True)
    manager = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta(ReferenceModel.Meta):
        constraints = _code_unique("site")


class Zone(OmniModel):
    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="zones")
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=["site", "code"], name="ohs_zone_code_unique")]

    def __str__(self) -> str:
        return f"{self.site.code} / {self.name}"


# ── SD02 Hazards and risk assessment ────────────────────────────────────────────────────────
class HazardCategory(ReferenceModel):
    """ISO 45001 § 6.1.2 — physical, chemical, biological, ergonomic, psychosocial…"""

    class Meta(ReferenceModel.Meta):
        constraints = _code_unique("hazard_category")


class Hazard(OmniModel):
    """One line of the risk register (document unique): hazard × work unit, before and after measures."""

    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        ARCHIVED = "archived", _("Archived")

    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="hazards")
    zone = models.ForeignKey(Zone, null=True, blank=True, on_delete=models.PROTECT, related_name="hazards")
    category = models.ForeignKey(HazardCategory, on_delete=models.PROTECT, related_name="hazards")
    activity = models.CharField(_("activity or work unit"), max_length=200)
    description = models.TextField(_("hazard and risk"))
    exposed = models.PositiveIntegerField(_("people exposed"), default=0)
    severity = models.PositiveSmallIntegerField(_("severity"), validators=SCALE)
    probability = models.PositiveSmallIntegerField(_("probability"), validators=SCALE)
    existing_measures = models.TextField(_("existing measures"), blank=True)
    residual_severity = models.PositiveSmallIntegerField(_("residual severity"), null=True, blank=True,
                                                         validators=SCALE)
    residual_probability = models.PositiveSmallIntegerField(_("residual probability"), null=True, blank=True,
                                                            validators=SCALE)
    assessed_on = models.DateField(_("assessed on"))
    review_due = models.DateField(_("review due"))
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        ordering = ["site__code", "-severity", "-probability"]
        constraints = [
            models.CheckConstraint(condition=Q(severity__gte=1, severity__lte=4, probability__gte=1,
                                               probability__lte=4), name="ohs_hazard_scale"),
            models.CheckConstraint(condition=Q(review_due__gte=models.F("assessed_on")),
                                   name="ohs_hazard_review_after"),
        ]
        indexes = [models.Index(fields=["entity", "status", "review_due"])]

    @property
    def score(self) -> int:
        return self.severity * self.probability

    @property
    def residual_score(self) -> int | None:
        if self.residual_severity and self.residual_probability:
            return self.residual_severity * self.residual_probability
        return None


# ── SD03 Incidents ──────────────────────────────────────────────────────────────────────────
class Incident(OmniModel):
    class Kind(models.TextChoices):
        NEAR_MISS = "near_miss", _("Near miss")
        FIRST_AID = "first_aid", _("Injury without lost time")
        LOST_TIME = "lost_time", _("Lost-time accident")
        COMMUTING = "commuting", _("Commuting accident")
        DISEASE = "disease", _("Occupational disease")
        FATAL = "fatal", _("Fatal accident")
        DAMAGE = "damage", _("Property damage")
        DANGEROUS = "dangerous", _("Dangerous situation")

    class Status(models.TextChoices):
        REPORTED = "reported", _("Reported")
        INVESTIGATING = "investigating", _("Under investigation")
        ACTIONS = "actions", _("Actions in progress")
        CLOSED = "closed", _("Closed")
        DISMISSED = "dismissed", _("Dismissed")

    DECLARABLE = (Kind.LOST_TIME, Kind.COMMUTING, Kind.DISEASE, Kind.FATAL)
    WITH_VICTIM = (Kind.FIRST_AID, Kind.LOST_TIME, Kind.COMMUTING, Kind.DISEASE, Kind.FATAL)

    number = models.CharField(_("number"), max_length=40)
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices)
    status = models.CharField(_("status"), max_length=14, choices=Status.choices, default=Status.REPORTED)
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="incidents")
    zone = models.ForeignKey(Zone, null=True, blank=True, on_delete=models.PROTECT, related_name="incidents")
    occurred_at = models.DateTimeField(_("occurred at"))
    title = models.CharField(_("title"), max_length=200)
    description = models.TextField(_("what happened"))
    immediate_measures = models.TextField(_("immediate measures"), blank=True)
    reported_by = models.ForeignKey(USER, null=True, on_delete=models.SET_NULL, related_name="+")
    reported_at = models.DateTimeField(_("reported at"), auto_now_add=True)
    hazard = models.ForeignKey(Hazard, null=True, blank=True, on_delete=models.SET_NULL, related_name="incidents")
    # Investigation (F05)
    investigator = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    causes = models.JSONField(_("cause tree"), default=list, blank=True)   # [{id, label, parent}]
    findings = models.TextField(_("investigation findings"), blank=True)
    # Declaration (F06)
    declaration_due = models.DateTimeField(_("declaration due"), null=True, blank=True)
    declared_on = models.DateField(_("declared on"), null=True, blank=True)
    declaration_ref = models.CharField(_("declaration reference"), max_length=60, blank=True)
    declared_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    closed_at = models.DateTimeField(null=True, blank=True)
    dismiss_reason = models.CharField(_("dismissal reason"), max_length=255, blank=True)

    class Meta:
        ordering = ["-occurred_at"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], name="ohs_incident_number_unique")]
        indexes = [models.Index(fields=["entity", "status"]), models.Index(fields=["entity", "occurred_at"])]

    def __str__(self) -> str:
        return self.number

    @property
    def declarable(self) -> bool:
        return self.kind in self.DECLARABLE

    @property
    def is_open(self) -> bool:
        return self.status not in (self.Status.CLOSED, self.Status.DISMISSED)


class Victim(OmniModel):
    """A person hurt in the incident. Injury and sick leave are sensitive (masked without ohs.view_medical)."""
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name="victims")
    employee = models.ForeignKey(Employee, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    external_name = models.CharField(_("name (not an employee)"), max_length=150, blank=True)
    injury = models.CharField(_("nature of the injury"), max_length=150, blank=True)
    body_part = models.CharField(_("body part"), max_length=100, blank=True)
    lost_days = models.PositiveIntegerField(_("lost days"), default=0)
    sick_leave_from = models.DateField(null=True, blank=True)
    sick_leave_to = models.DateField(null=True, blank=True)
    medical_note = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(employee__isnull=False) | ~Q(external_name=""), name="ohs_victim_who"),
            models.CheckConstraint(condition=Q(sick_leave_to__isnull=True) | Q(sick_leave_from__isnull=False) & Q(
                sick_leave_to__gte=models.F("sick_leave_from")), name="ohs_victim_leave"),
        ]

    @property
    def name(self) -> str:
        return self.employee.full_name if self.employee_id else self.external_name


class Witness(OmniModel):
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name="witnesses")
    name = models.CharField(_("name"), max_length=150)
    contact = models.CharField(_("contact"), max_length=100, blank=True)
    statement = models.TextField(_("statement"), blank=True)


# ── SD05 Corrective and preventive actions ──────────────────────────────────────────────────
class Action(OmniModel):
    """A CAPA item, carried out as a task of module 12 (RG13: its status follows the task)."""

    class Kind(models.TextChoices):
        CORRECTIVE = "corrective", _("Corrective")
        PREVENTIVE = "preventive", _("Preventive")

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")

    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.CORRECTIVE)
    title = models.CharField(_("action"), max_length=200)
    incident = models.ForeignKey(Incident, null=True, blank=True, on_delete=models.PROTECT, related_name="actions")
    hazard = models.ForeignKey(Hazard, null=True, blank=True, on_delete=models.PROTECT, related_name="actions")
    inspection = models.ForeignKey("Inspection", null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="actions")
    owner = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    due_on = models.DateField(_("due on"))
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    task_id = models.UUIDField(null=True, blank=True, db_index=True)
    done_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["status", "due_on"]
        constraints = [models.CheckConstraint(
            condition=Q(incident__isnull=False) | Q(hazard__isnull=False) | Q(inspection__isnull=False),
            name="ohs_action_origin")]


# ── SD06 Personal protective equipment ──────────────────────────────────────────────────────
class PpeItem(ReferenceModel):
    category = models.CharField(_("category"), max_length=60, blank=True)
    standard = models.CharField(_("standard"), max_length=60, blank=True)
    sizes = models.JSONField(_("sizes"), default=list, blank=True)
    renewal_months = models.PositiveSmallIntegerField(_("renewal (months, 0 = none)"), default=0)
    product_id = models.UUIDField(null=True, blank=True)   # optional link to module 120 Products

    class Meta(ReferenceModel.Meta):
        constraints = _code_unique("ppe_item")


class PpeIssue(OmniModel):
    class Status(models.TextChoices):
        ISSUED = "issued", _("Issued")
        RETURNED = "returned", _("Returned")
        LOST = "lost", _("Lost or worn out")

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="ppe_issues")
    item = models.ForeignKey(PpeItem, on_delete=models.PROTECT, related_name="issues")
    size = models.CharField(_("size"), max_length=20, blank=True)
    quantity = models.PositiveSmallIntegerField(_("quantity"), default=1)
    issued_on = models.DateField(_("issued on"))
    renew_on = models.DateField(_("renew on"), null=True, blank=True)
    acknowledged = models.BooleanField(_("receipt acknowledged"), default=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ISSUED)
    returned_on = models.DateField(null=True, blank=True)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-issued_on"]
        constraints = [models.CheckConstraint(condition=Q(quantity__gte=1), name="ohs_ppe_quantity")]
        indexes = [models.Index(fields=["entity", "status", "renew_on"])]


# ── SD07 Inspections ────────────────────────────────────────────────────────────────────────
class InspectionTemplate(ReferenceModel):
    items = models.JSONField(_("checklist"), default=list)   # [{code, label}]

    class Meta(ReferenceModel.Meta):
        constraints = _code_unique("inspection_template")


class Inspection(OmniModel):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")

    number = models.CharField(max_length=40)
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="inspections")
    zone = models.ForeignKey(Zone, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    template = models.ForeignKey(InspectionTemplate, on_delete=models.PROTECT, related_name="inspections")
    planned_on = models.DateField(_("planned on"))
    inspector = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PLANNED)
    done_on = models.DateField(null=True, blank=True)
    answers = models.JSONField(default=dict, blank=True)    # {code: "ok"|"ko"|"na"}
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-planned_on"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], name="ohs_inspection_number_unique")]

    @property
    def score(self) -> int | None:
        rated = [v for v in self.answers.values() if v in ("ok", "ko")]
        return round(100 * rated.count("ok") / len(rated)) if rated else None


# ── SD08 Work permits ───────────────────────────────────────────────────────────────────────
class PermitType(ReferenceModel):
    """Hot work, work at height, confined space, electrical… `qualifications` = codes of module 129."""
    qualifications = models.JSONField(_("required qualifications"), default=list, blank=True)
    checklist = models.JSONField(_("precautions"), default=list, blank=True)   # [label]
    max_hours = models.PositiveSmallIntegerField(_("maximum duration (hours, 0 = P10)"), default=0)

    class Meta(ReferenceModel.Meta):
        constraints = _code_unique("permit_type")


class WorkPermit(OmniModel):
    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        APPROVED = "approved", _("Approved")
        CLOSED = "closed", _("Closed")
        EXPIRED = "expired", _("Expired")
        REJECTED = "rejected", _("Rejected")
        CANCELLED = "cancelled", _("Cancelled")

    number = models.CharField(max_length=40)
    ptype = models.ForeignKey(PermitType, on_delete=models.PROTECT, related_name="permits")
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="permits")
    zone = models.ForeignKey(Zone, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    work = models.TextField(_("work to do"))
    contractor = models.CharField(_("contractor"), max_length=150, blank=True)
    workers = models.ManyToManyField(Employee, related_name="work_permits", blank=True)
    valid_from = models.DateTimeField(_("valid from"))
    valid_to = models.DateTimeField(_("valid to"))
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.REQUESTED)
    precautions = models.JSONField(default=list, blank=True)   # labels checked at approval
    requested_by = models.ForeignKey(USER, null=True, on_delete=models.SET_NULL, related_name="+")
    approved_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approved_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    closed_at = models.DateTimeField(null=True, blank=True)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-valid_from"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], name="ohs_permit_number_unique"),
            models.CheckConstraint(condition=Q(valid_to__gt=models.F("valid_from")), name="ohs_permit_period"),
        ]


# ── SD09 Attachments (T12) ──────────────────────────────────────────────────────────────────
class Attachment(OmniModel):
    """Photo, certificate or report attached to one incident, hazard or inspection; private, served by the API.

    `medical` files (sick-leave certificates…) are read only with ohs.view_medical (RG20).
    """
    incident = models.ForeignKey(Incident, null=True, blank=True, on_delete=models.CASCADE, related_name="attachments")
    hazard = models.ForeignKey(Hazard, null=True, blank=True, on_delete=models.CASCADE, related_name="attachments")
    inspection = models.ForeignKey(Inspection, null=True, blank=True, on_delete=models.CASCADE,
                                   related_name="attachments")
    title = models.CharField(_("title"), max_length=200)
    file = models.FileField(upload_to="ohs/%Y/%m/")
    size = models.PositiveIntegerField(default=0)
    content_type = models.CharField(max_length=100, blank=True)
    medical = models.BooleanField(_("medical document"), default=False)
    uploaded_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.CheckConstraint(
            condition=Q(incident__isnull=False, hazard__isnull=True, inspection__isnull=True)
            | Q(incident__isnull=True, hazard__isnull=False, inspection__isnull=True)
            | Q(incident__isnull=True, hazard__isnull=True, inspection__isnull=False),
            name="ohs_attachment_one_target")]
