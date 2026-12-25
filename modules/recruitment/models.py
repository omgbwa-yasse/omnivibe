"""Models of module 34 Recrutement (docs/06-classes.md).

SD01 requisitions, SD02 openings and pipelines, SD03 candidates and consent, SD04 applications,
SD05 interviews, SD06 scorecards and evaluations, SD07 job offers, SD08 talent pools and messages.
No field on age, sex, family, nationality or religion (OIT 111, 01b N3): legal data is typed at hire time only.
"""
from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from modules.hr.models import Employee, Job
from omni.core.models import OmniModel, Unit

MONEY = {"max_digits": 14, "decimal_places": 2}
USER = settings.AUTH_USER_MODEL


def _code_unique(name: str) -> list[models.UniqueConstraint]:
    return [models.UniqueConstraint(fields=["entity", "code"], name=f"rec_{name}_code_unique")]


class ReferenceModel(OmniModel):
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


# ── Reference data ──────────────────────────────────────────────────────────────────────────
class RequisitionReason(ReferenceModel):
    replacement = models.BooleanField(_("replacement"), default=False)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("requisition reason")
        constraints = _code_unique("reason")


class Source(ReferenceModel):
    unit_cost = models.DecimalField(_("indicative cost"), default=Decimal("0"), **MONEY)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("source")
        constraints = _code_unique("source")


class RejectionReason(ReferenceModel):
    class Side(models.TextChoices):
        COMPANY = "company", _("Company")
        CANDIDATE = "candidate", _("Candidate")

    side = models.CharField(_("side"), max_length=10, choices=Side.choices, default=Side.COMPANY)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("rejection reason")
        constraints = _code_unique("rejection")


class StageRole(models.TextChoices):
    SCREENING = "screening", _("Screening")
    INTERVIEW = "interview", _("Interview")
    TEST = "test", _("Test")
    OFFER = "offer", _("Offer")
    HIRED = "hired", _("Hired")


class PipelineTemplate(ReferenceModel):
    class Meta(ReferenceModel.Meta):
        verbose_name = _("pipeline template")
        constraints = _code_unique("pipeline")


class PipelineStage(models.Model):
    template = models.ForeignKey(PipelineTemplate, on_delete=models.CASCADE, related_name="stages")
    name = models.CharField(_("name"), max_length=80)
    role = models.CharField(_("role"), max_length=10, choices=StageRole.choices)
    order = models.PositiveSmallIntegerField(_("order"), default=0)

    class Meta:
        ordering = ["order"]

    def __str__(self) -> str:
        return self.name


class Scorecard(ReferenceModel):
    class Meta(ReferenceModel.Meta):
        verbose_name = _("scorecard")
        constraints = _code_unique("scorecard")


class ScorecardCriterion(models.Model):
    scorecard = models.ForeignKey(Scorecard, on_delete=models.CASCADE, related_name="criteria")
    label = models.CharField(_("label"), max_length=120)
    description = models.CharField(_("description"), max_length=255, blank=True)
    weight = models.PositiveSmallIntegerField(_("weight"), default=1)
    order = models.PositiveSmallIntegerField(_("order"), default=0)

    class Meta:
        ordering = ["order"]
        constraints = [models.CheckConstraint(condition=models.Q(weight__gte=1, weight__lte=5),
                                              name="rec_criterion_weight_1_5")]

    def __str__(self) -> str:
        return self.label


class MessageTemplate(ReferenceModel):
    subject = models.CharField(_("subject"), max_length=200)
    body = models.TextField(_("body"))

    class Meta(ReferenceModel.Meta):
        verbose_name = _("message template")
        constraints = _code_unique("template")


class TalentPool(ReferenceModel):
    description = models.CharField(_("description"), max_length=255, blank=True)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("talent pool")
        constraints = _code_unique("pool")


# ── SD01 Requisitions ───────────────────────────────────────────────────────────────────────
class Requisition(OmniModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SUBMITTED = "submitted", _("Submitted")
        HR_OK = "hr_ok", _("Validated by HR")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")
        CANCELLED = "cancelled", _("Cancelled")

    number = models.CharField(_("number"), max_length=40, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="+")
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="+")
    headcount = models.PositiveSmallIntegerField(_("positions"), default=1)
    reason = models.ForeignKey(RequisitionReason, on_delete=models.PROTECT, related_name="requisitions")
    replaced_employee = models.ForeignKey(Employee, null=True, blank=True, on_delete=models.SET_NULL,
                                          related_name="+")
    contract_kind = models.CharField(_("contract kind"), max_length=16, blank=True)
    salary = models.DecimalField(_("indicative salary"), null=True, blank=True, **MONEY)
    currency = models.CharField(_("currency"), max_length=3, blank=True)
    wanted_on = models.DateField(_("wanted on"), null=True, blank=True)
    out_of_plan = models.BooleanField(_("out of plan"), default=False)
    justification = models.TextField(_("justification"), blank=True)
    requested_by = models.ForeignKey(USER, null=True, on_delete=models.SET_NULL, related_name="+")
    validated_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    decided_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    decision_note = models.TextField(_("decision note"), blank=True)

    class Meta:
        ordering = ["-created_at"]


# ── SD02 Openings ───────────────────────────────────────────────────────────────────────────
class Opening(OmniModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PUBLISHED = "published", _("Published")
        PAUSED = "paused", _("Paused")
        FILLED = "filled", _("Filled")
        CANCELLED = "cancelled", _("Cancelled")

    OPEN = (Status.PUBLISHED, Status.PAUSED)

    number = models.CharField(_("number"), max_length=40, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    requisition = models.ForeignKey(Requisition, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="openings")
    title = models.CharField(_("title"), max_length=150)
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="+")
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="+")
    contract_kind = models.CharField(_("contract kind"), max_length=16, blank=True)
    location = models.CharField(_("place"), max_length=150, blank=True)
    description = models.TextField(_("description"), blank=True)
    profile = models.TextField(_("profile"), blank=True)
    salary_shown = models.CharField(_("salary shown"), max_length=80, blank=True)
    deadline = models.DateField(_("deadline"), null=True, blank=True)
    headcount = models.PositiveSmallIntegerField(_("positions"), default=1)
    internal = models.BooleanField(_("published internally"), default=False)
    recruiter = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    panel = models.ManyToManyField(USER, blank=True, related_name="recruitment_panels")
    scorecard = models.ForeignKey(Scorecard, null=True, blank=True, on_delete=models.PROTECT, related_name="openings")
    published_at = models.DateTimeField(null=True, blank=True, editable=False)
    filled_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.number} {self.title}"


class OpeningStage(models.Model):
    """Pipeline copied from the template when the opening is created (RG03)."""
    opening = models.ForeignKey(Opening, on_delete=models.CASCADE, related_name="stages")
    name = models.CharField(_("name"), max_length=80)
    role = models.CharField(_("role"), max_length=10, choices=StageRole.choices)
    order = models.PositiveSmallIntegerField(_("order"), default=0)

    class Meta:
        ordering = ["order"]

    def __str__(self) -> str:
        return self.name


# ── SD03 Candidates ─────────────────────────────────────────────────────────────────────────
class Candidate(OmniModel):
    last_name = models.CharField(_("last name"), max_length=100)
    first_names = models.CharField(_("first names"), max_length=150, blank=True)
    email = models.EmailField(_("email"), blank=True)
    phone = models.CharField(_("phone"), max_length=30, blank=True)
    phone_key = models.CharField(max_length=30, blank=True, editable=False, db_index=True)
    city = models.CharField(_("city"), max_length=100, blank=True)
    tags = models.JSONField(_("tags"), default=list, blank=True)
    notes = models.TextField(_("notes"), blank=True)
    employee = models.ForeignKey(Employee, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="recruitment_candidacies")
    last_activity_at = models.DateTimeField(null=True, blank=True, editable=False)
    anonymized_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["last_name", "first_names"]
        indexes = [models.Index(fields=["entity", "email"])]

    @property
    def full_name(self) -> str:
        return " ".join(p for p in (self.last_name.upper(), self.first_names) if p)

    def __str__(self) -> str:
        return self.full_name


class CandidateDocument(OmniModel):
    class Kind(models.TextChoices):
        CV = "cv", _("CV")
        LETTER = "letter", _("Cover letter")
        DIPLOMA = "diploma", _("Diploma")
        OTHER = "other", _("Other")

    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name="documents")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.CV)
    file = models.FileField(_("file"), upload_to="recruitment/%Y/%m/")
    name = models.CharField(_("name"), max_length=200)
    size = models.PositiveIntegerField(default=0)


class Consent(OmniModel):
    class Scope(models.TextChoices):
        APPLICATION = "application", _("Application")
        POOL = "pool", _("Talent pool")

    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name="consents")
    scope = models.CharField(_("scope"), max_length=12, choices=Scope.choices, default=Scope.APPLICATION)
    given_on = models.DateField(_("given on"))
    origin = models.CharField(_("origin"), max_length=40, default="entry")
    text = models.TextField(_("text accepted"), blank=True)
    months = models.PositiveSmallIntegerField(_("duration (months)"), default=24)

    class Meta:
        ordering = ["-given_on"]


# ── SD04 Applications ───────────────────────────────────────────────────────────────────────
class Application(OmniModel):
    class Status(models.TextChoices):
        OPEN = "open", _("In progress")
        REJECTED = "rejected", _("Rejected")
        WITHDRAWN = "withdrawn", _("Withdrawn")
        TRANSFERRED = "transferred", _("Transferred")
        HIRED = "hired", _("Hired")

    candidate = models.ForeignKey(Candidate, on_delete=models.PROTECT, related_name="applications")
    opening = models.ForeignKey(Opening, on_delete=models.PROTECT, related_name="applications")
    stage = models.ForeignKey(OpeningStage, on_delete=models.PROTECT, related_name="applications")
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.OPEN,
                              editable=False)
    source = models.ForeignKey(Source, null=True, blank=True, on_delete=models.PROTECT, related_name="applications")
    referrer = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    internal = models.BooleanField(default=False, editable=False)
    rejection_reason = models.ForeignKey(RejectionReason, null=True, blank=True, on_delete=models.PROTECT,
                                         related_name="applications")
    closed_at = models.DateTimeField(null=True, blank=True, editable=False)
    moved_at = models.DateTimeField(null=True, blank=True, editable=False)
    manager_informed = models.BooleanField(default=False, editable=False)
    transferred_to = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    employee = models.ForeignKey(Employee, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["candidate", "opening"], condition=models.Q(status="open"),
                                               name="rec_one_open_application")]  # RG06


class StageMove(models.Model):
    """T4 — every change of stage or status, with who and when."""
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="moves")
    from_stage = models.ForeignKey(OpeningStage, null=True, on_delete=models.SET_NULL, related_name="+")
    to_stage = models.ForeignKey(OpeningStage, null=True, on_delete=models.SET_NULL, related_name="+")
    status = models.CharField(max_length=12, blank=True)
    comment = models.CharField(max_length=500, blank=True)
    by = models.ForeignKey(USER, null=True, on_delete=models.SET_NULL, related_name="+")
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["at"]

    def __str__(self) -> str:
        return f"{self.application_id} → {self.to_stage_id} {self.status}"


class ApplicationComment(OmniModel):
    """F18 — internal, never shown to the candidate."""
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="comments")
    text = models.TextField(_("text"))

    class Meta:
        ordering = ["created_at"]


# ── SD05 Interviews ─────────────────────────────────────────────────────────────────────────
class Interview(OmniModel):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")
        NO_SHOW = "no_show", _("No show")

    class Mode(models.TextChoices):
        PHONE = "phone", _("Phone")
        VIDEO = "video", _("Video")
        ONSITE = "onsite", _("On site")

    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="interviews")
    starts_at = models.DateTimeField(_("start"))
    minutes = models.PositiveSmallIntegerField(_("duration (minutes)"), default=45)
    mode = models.CharField(_("mode"), max_length=8, choices=Mode.choices, default=Mode.ONSITE)
    place = models.CharField(_("place or link"), max_length=255, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PLANNED,
                              editable=False)
    report = models.TextField(_("report"), blank=True)
    reminded = models.BooleanField(default=False, editable=False)

    class Meta:
        ordering = ["starts_at"]


class InterviewPanelist(models.Model):
    interview = models.ForeignKey(Interview, on_delete=models.CASCADE, related_name="panelists")
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["interview", "user"], name="rec_panelist_unique")]

    def __str__(self) -> str:
        return str(self.user_id)


# ── SD06 Evaluations ────────────────────────────────────────────────────────────────────────
class Evaluation(OmniModel):
    class Recommendation(models.TextChoices):
        STRONG_YES = "strong_yes", _("Strong yes")
        YES = "yes", _("Yes")
        NO = "no", _("No")
        STRONG_NO = "strong_no", _("Strong no")

    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="evaluations")
    interview = models.ForeignKey(Interview, null=True, blank=True, on_delete=models.SET_NULL,
                                  related_name="evaluations")
    evaluator = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    recommendation = models.CharField(_("recommendation"), max_length=10, choices=Recommendation.choices,
                                      blank=True)
    comment = models.TextField(_("comment"), blank=True)
    overall = models.DecimalField(_("overall score"), max_digits=4, decimal_places=2, null=True, blank=True,
                                  editable=False)
    submitted_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["application", "evaluator"], name="rec_one_evaluation")]


class EvaluationScore(models.Model):
    evaluation = models.ForeignKey(Evaluation, on_delete=models.CASCADE, related_name="scores")
    criterion = models.ForeignKey(ScorecardCriterion, on_delete=models.PROTECT, related_name="+")
    score = models.PositiveSmallIntegerField(_("score"))

    class Meta:
        constraints = [models.UniqueConstraint(fields=["evaluation", "criterion"], name="rec_score_unique"),
                       models.CheckConstraint(condition=models.Q(score__gte=1, score__lte=5),
                                              name="rec_score_1_5")]

    def __str__(self) -> str:
        return str(self.score)


# ── SD07 Job offers ─────────────────────────────────────────────────────────────────────────
class JobOffer(OmniModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PENDING = "pending_approval", _("Awaiting approval")
        APPROVED = "approved", _("Approved")
        SENT = "sent", _("Sent")
        ACCEPTED = "accepted", _("Accepted")
        DECLINED = "declined", _("Declined")
        EXPIRED = "expired", _("Expired")
        WITHDRAWN = "withdrawn", _("Withdrawn")

    application = models.ForeignKey(Application, on_delete=models.PROTECT, related_name="offers")
    status = models.CharField(_("status"), max_length=16, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    salary = models.DecimalField(_("salary"), **MONEY)
    currency = models.CharField(_("currency"), max_length=3)
    start_on = models.DateField(_("start date"))
    contract_type_code = models.CharField(_("contract type"), max_length=30, blank=True)
    ends_on = models.DateField(_("end date"), null=True, blank=True)
    probation_months = models.PositiveSmallIntegerField(_("probation (months)"), null=True, blank=True)
    benefits = models.TextField(_("benefits"), blank=True)
    respond_by = models.DateField(_("respond by"))
    needs_approval = models.BooleanField(default=False, editable=False)
    approved_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    sent_at = models.DateTimeField(null=True, blank=True, editable=False)
    answered_at = models.DateTimeField(null=True, blank=True, editable=False)
    note = models.TextField(_("note"), blank=True)

    class Meta:
        ordering = ["-created_at"]


# ── SD08 Pools and messages ─────────────────────────────────────────────────────────────────
class PoolMember(models.Model):
    pool = models.ForeignKey(TalentPool, on_delete=models.CASCADE, related_name="members")
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name="pools")
    added_at = models.DateTimeField(auto_now_add=True)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["pool", "candidate"], name="rec_pool_member_unique")]

    def __str__(self) -> str:
        return str(self.candidate_id)


class CandidateMessage(OmniModel):
    class Status(models.TextChoices):
        QUEUED = "queued", _("To send")
        SENT = "sent", _("Sent")

    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name="messages")
    application = models.ForeignKey(Application, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="messages")
    template = models.ForeignKey(MessageTemplate, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    subject = models.CharField(_("subject"), max_length=200)
    body = models.TextField(_("body"))
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.QUEUED, editable=False)

    class Meta:
        ordering = ["-created_at"]
