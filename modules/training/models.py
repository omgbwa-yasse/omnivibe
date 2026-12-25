"""Models of module 129 Formation et compétences (docs/06-classes.md).

SD01 skills and scales, SD02 job profiles, SD03 employee skills, SD04 catalogue, SD05 needs and plan,
SD06 qualifications, SD07 sessions, SD08 evaluations and certificates, SD09 development plans.
"""
from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from modules.hr.models import Employee, Job
from omni.core.models import OmniModel

MONEY = {"max_digits": 14, "decimal_places": 2, "default": Decimal("0")}
USER = settings.AUTH_USER_MODEL


def _code_unique(name: str) -> list[models.UniqueConstraint]:
    return [models.UniqueConstraint(fields=["entity", "code"], name=f"trn_{name}_code_unique")]


class ReferenceModel(OmniModel):
    """Code unique in the entity (RG01); archived instead of deleted when used (T6)."""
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


# ── SD01 Skills ─────────────────────────────────────────────────────────────────────────────
class SkillScale(ReferenceModel):
    class Meta(ReferenceModel.Meta):
        verbose_name = _("level scale")
        constraints = _code_unique("scale")


class SkillLevel(models.Model):
    scale = models.ForeignKey(SkillScale, on_delete=models.CASCADE, related_name="levels")
    rank = models.PositiveSmallIntegerField(_("rank"))
    name = models.CharField(_("name"), max_length=60)
    description = models.CharField(_("description"), max_length=255, blank=True)

    class Meta:
        ordering = ["rank"]
        constraints = [models.UniqueConstraint(fields=["scale", "rank"], name="trn_level_rank_unique")]

    def __str__(self) -> str:
        return f"{self.rank} {self.name}"


class SkillFamily(ReferenceModel):
    scale = models.ForeignKey(SkillScale, on_delete=models.PROTECT, related_name="families")

    class Meta(ReferenceModel.Meta):
        verbose_name = _("skill family")
        constraints = _code_unique("family")


class Skill(ReferenceModel):
    family = models.ForeignKey(SkillFamily, on_delete=models.PROTECT, related_name="skills")
    description = models.TextField(_("description"), blank=True)
    external_uri = models.URLField(_("external URI (ESCO)"), blank=True)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("skill")
        constraints = _code_unique("skill")


# ── SD02 Job profiles ───────────────────────────────────────────────────────────────────────
class JobSkillRequirement(OmniModel):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="skill_requirements")
    skill = models.ForeignKey(Skill, on_delete=models.PROTECT, related_name="requirements")
    level = models.PositiveSmallIntegerField(_("required level"))
    critical = models.BooleanField(_("critical"), default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["job", "skill"], name="trn_job_skill_unique")]

    def __str__(self) -> str:
        return f"{self.job} · {self.skill} ≥ {self.level}"


# ── SD03 Employee skills ────────────────────────────────────────────────────────────────────
class SkillAssessment(OmniModel):
    class Source(models.TextChoices):
        MANAGER = "manager", _("Manager")
        TRAINING = "training", _("Training")
        SELF = "self", _("Self-assessment")
        IMPORT = "import", _("Import")

    class Status(models.TextChoices):
        PROPOSED = "proposed", _("Proposed")
        VALIDATED = "validated", _("Validated")
        REJECTED = "rejected", _("Rejected")

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="skill_assessments")
    skill = models.ForeignKey(Skill, on_delete=models.PROTECT, related_name="assessments")
    level = models.PositiveSmallIntegerField(_("level"))
    source = models.CharField(_("source"), max_length=10, choices=Source.choices)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PROPOSED)
    assessed_on = models.DateField(_("assessed on"))
    comment = models.TextField(_("comment"), blank=True)
    session = models.ForeignKey("Session", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    decided_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-assessed_on", "-created_at"]
        indexes = [models.Index(fields=["employee", "skill", "status"])]

    def __str__(self) -> str:
        return f"{self.employee} · {self.skill} = {self.level}"


class EmployeeSkill(OmniModel):
    """Current level = last validated assessment (RG03)."""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="skills")
    skill = models.ForeignKey(Skill, on_delete=models.PROTECT, related_name="holders")
    level = models.PositiveSmallIntegerField(_("level"))
    assessed_on = models.DateField(_("assessed on"))
    assessment = models.ForeignKey(SkillAssessment, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["employee", "skill"], name="trn_emp_skill_unique")]

    def __str__(self) -> str:
        return f"{self.employee} · {self.skill} = {self.level}"


# ── SD04 Catalogue ──────────────────────────────────────────────────────────────────────────
class CourseCategory(ReferenceModel):
    color = models.CharField(_("colour"), max_length=7, blank=True)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("course category")
        constraints = _code_unique("category")


class Provider(ReferenceModel):
    contact = models.CharField(_("contact"), max_length=255, blank=True)
    accreditation_number = models.CharField(_("accreditation number"), max_length=60, blank=True)
    accreditation_until = models.DateField(_("accreditation valid until"), null=True, blank=True)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("training provider")
        constraints = _code_unique("provider")


class Trainer(OmniModel):
    """Internal (employee) or external trainer."""
    employee = models.ForeignKey(Employee, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    name = models.CharField(_("name"), max_length=150, blank=True)
    provider = models.ForeignKey(Provider, null=True, blank=True, on_delete=models.PROTECT, related_name="trainers")
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.label

    @property
    def label(self) -> str:
        return self.employee.full_name if self.employee_id else self.name


class EvaluationForm(ReferenceModel):
    class Kind(models.TextChoices):
        REACTION = "reaction", _("Hot (participant)")
        FOLLOW_UP = "follow_up", _("Cold (manager)")

    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.REACTION)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("evaluation form")
        constraints = _code_unique("form")


class EvaluationQuestion(models.Model):
    class Kind(models.TextChoices):
        SCORE = "score", _("Score 1–5")
        TEXT = "text", _("Free text")

    form = models.ForeignKey(EvaluationForm, on_delete=models.CASCADE, related_name="questions")
    order = models.PositiveSmallIntegerField(default=0)
    code = models.CharField(max_length=30)
    text = models.CharField(_("question"), max_length=255)
    kind = models.CharField(max_length=5, choices=Kind.choices, default=Kind.SCORE)

    class Meta:
        ordering = ["order"]
        constraints = [models.UniqueConstraint(fields=["form", "code"], name="trn_question_code_unique")]

    def __str__(self) -> str:
        return self.text


# ── SD06 Qualifications ─────────────────────────────────────────────────────────────────────
class QualificationType(ReferenceModel):
    """T1 — validity, notice and recycling; `blocking` = refuse a shift assignment when missing (D2)."""
    validity_months = models.PositiveSmallIntegerField(_("validity (months)"), null=True, blank=True)
    notice_days = models.PositiveSmallIntegerField(_("notice (days)"), null=True, blank=True)
    recycling_course = models.ForeignKey("Course", null=True, blank=True, on_delete=models.SET_NULL,
                                         related_name="+")
    blocking = models.BooleanField(_("blocking"), default=False)
    source = models.CharField(_("source"), max_length=255, blank=True)
    verify = models.BooleanField(_("to be verified"), default=False)
    required_for_jobs = models.ManyToManyField(Job, blank=True, related_name="required_qualifications")

    class Meta(ReferenceModel.Meta):
        verbose_name = _("qualification type")
        constraints = _code_unique("qtype")


class Course(ReferenceModel):
    class Modality(models.TextChoices):
        ONSITE = "onsite", _("On site")
        REMOTE = "remote", _("Remote")
        BLENDED = "blended", _("Blended")
        ON_JOB = "on_job", _("On the job")

    category = models.ForeignKey(CourseCategory, null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="courses")
    internal = models.BooleanField(_("internal"), default=True)
    provider = models.ForeignKey(Provider, null=True, blank=True, on_delete=models.PROTECT, related_name="courses")
    modality = models.CharField(_("modality"), max_length=8, choices=Modality.choices, default=Modality.ONSITE)
    hours = models.DecimalField(_("duration (hours)"), max_digits=6, decimal_places=1, default=Decimal("7"))
    objectives = models.TextField(_("objectives"), blank=True)
    program = models.TextField(_("programme"), blank=True)
    prerequisites = models.TextField(_("prerequisites"), blank=True)
    audience = models.CharField(_("audience"), max_length=255, blank=True)
    cost_per_participant = models.DecimalField(_("cost per participant"), **MONEY)
    attendance_threshold = models.PositiveSmallIntegerField(_("attendance threshold (%)"), null=True, blank=True)
    pass_mark = models.DecimalField(_("pass mark"), max_digits=5, decimal_places=2, null=True, blank=True)
    qualification_type = models.ForeignKey(QualificationType, null=True, blank=True, on_delete=models.PROTECT,
                                           related_name="courses")
    reaction_form = models.ForeignKey(EvaluationForm, null=True, blank=True, on_delete=models.PROTECT,
                                      related_name="+")
    visible = models.BooleanField(_("visible to employees"), default=True)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("course")
        constraints = _code_unique("course")


class CourseSkill(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="skill_targets")
    skill = models.ForeignKey(Skill, on_delete=models.PROTECT, related_name="courses")
    level = models.PositiveSmallIntegerField(_("level reached"))

    class Meta:
        constraints = [models.UniqueConstraint(fields=["course", "skill"], name="trn_course_skill_unique")]

    def __str__(self) -> str:
        return f"{self.course} → {self.skill} {self.level}"


class Qualification(OmniModel):
    class Status(models.TextChoices):
        VALID = "valid", _("Valid")
        EXPIRED = "expired", _("Expired")
        REVOKED = "revoked", _("Revoked")

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="qualifications")
    qtype = models.ForeignKey(QualificationType, on_delete=models.PROTECT, related_name="qualifications")
    obtained_on = models.DateField(_("obtained on"))
    expires_on = models.DateField(_("expires on"), null=True, blank=True)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.VALID)
    session = models.ForeignKey("Session", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    proof = models.CharField(_("proof"), max_length=255, blank=True)
    revoked_reason = models.CharField(_("revocation reason"), max_length=255, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    notice_sent_on = models.DateField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["expires_on"]
        indexes = [models.Index(fields=["employee", "qtype", "status"]), models.Index(fields=["entity", "expires_on"])]

    def __str__(self) -> str:
        return f"{self.employee} · {self.qtype}"


# ── SD05 Needs and plan ─────────────────────────────────────────────────────────────────────
class TrainingPlan(OmniModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        APPROVED = "approved", _("Approved")
        CLOSED = "closed", _("Closed")

    year = models.PositiveSmallIntegerField(_("year"))
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.DRAFT)
    budget = models.DecimalField(_("budget"), **MONEY)
    approved_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-year"]
        constraints = [models.UniqueConstraint(fields=["entity", "year"], name="trn_plan_year_unique")]

    def __str__(self) -> str:
        return str(self.year)


class PlanLine(OmniModel):
    plan = models.ForeignKey(TrainingPlan, on_delete=models.CASCADE, related_name="lines")
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="plan_lines")
    seats = models.PositiveIntegerField(_("seats"), default=1)
    budget = models.DecimalField(_("budget"), **MONEY)
    note = models.CharField(_("note"), max_length=255, blank=True)

    class Meta:
        ordering = ["course__name"]

    def __str__(self) -> str:
        return f"{self.plan} · {self.course}"


class TrainingNeed(OmniModel):
    class Origin(models.TextChoices):
        GAP = "gap", _("Skill gap")
        MANAGER = "manager", _("Manager")
        EMPLOYEE = "employee", _("Employee request")
        REGULATORY = "regulatory", _("Regulatory")
        PROJECT = "project", _("Project")

    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        MANAGER_APPROVED = "manager_ok", _("Approved by the manager")
        APPROVED = "approved", _("Approved")
        PLANNED = "planned", _("Planned")
        DONE = "done", _("Done")
        REJECTED = "rejected", _("Rejected")

    OPEN = ("requested", "manager_ok", "approved", "planned")

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="training_needs")
    course = models.ForeignKey(Course, null=True, blank=True, on_delete=models.PROTECT, related_name="needs")
    skill = models.ForeignKey(Skill, null=True, blank=True, on_delete=models.PROTECT, related_name="needs")
    target_level = models.PositiveSmallIntegerField(null=True, blank=True)
    qualification_type = models.ForeignKey(QualificationType, null=True, blank=True, on_delete=models.PROTECT,
                                           related_name="needs")
    origin = models.CharField(_("origin"), max_length=10, choices=Origin.choices)
    priority = models.PositiveSmallIntegerField(_("priority"), default=2)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.REQUESTED)
    reason = models.TextField(_("reason"), blank=True)
    decision_note = models.CharField(_("decision note"), max_length=255, blank=True)
    manager_decided_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    decided_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    decided_at = models.DateTimeField(null=True, blank=True)
    plan_line = models.ForeignKey(PlanLine, null=True, blank=True, on_delete=models.SET_NULL, related_name="needs")

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["entity", "status"]), models.Index(fields=["employee", "status"])]

    def __str__(self) -> str:
        return f"{self.employee} · {self.course or self.skill or self.qualification_type}"


# ── SD07 Sessions ───────────────────────────────────────────────────────────────────────────
class Session(OmniModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        OPEN = "open", _("Open for enrolment")
        CONFIRMED = "confirmed", _("Confirmed")
        HELD = "held", _("Held")
        CLOSED = "closed", _("Closed")
        CANCELLED = "cancelled", _("Cancelled")

    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="sessions")
    plan_line = models.ForeignKey(PlanLine, null=True, blank=True, on_delete=models.SET_NULL, related_name="sessions")
    starts_on = models.DateField(_("start"))
    ends_on = models.DateField(_("end"))
    place = models.CharField(_("place"), max_length=255, blank=True)
    capacity_min = models.PositiveIntegerField(_("minimum participants"), default=0)
    capacity_max = models.PositiveIntegerField(_("maximum participants"), default=12)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT)
    trainers = models.ManyToManyField(Trainer, blank=True, related_name="sessions")
    historical = models.BooleanField(default=False, editable=False)
    cancel_reason = models.CharField(_("cancellation reason"), max_length=255, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    reminded = models.BooleanField(default=False, editable=False)

    class Meta:
        ordering = ["-starts_on"]
        indexes = [models.Index(fields=["entity", "status", "starts_on"])]
        constraints = [models.CheckConstraint(condition=models.Q(ends_on__gte=models.F("starts_on")),
                                              name="trn_session_dates")]

    def __str__(self) -> str:
        return f"{self.number or self.course.code} {self.starts_on:%d/%m/%Y}"


class SessionSlot(models.Model):
    class Part(models.TextChoices):
        AM = "am", _("Morning")
        PM = "pm", _("Afternoon")

    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="slots")
    date = models.DateField()
    part = models.CharField(max_length=2, choices=Part.choices)
    hours = models.DecimalField(max_digits=4, decimal_places=1)

    class Meta:
        ordering = ["date", "part"]
        constraints = [models.UniqueConstraint(fields=["session", "date", "part"], name="trn_slot_unique")]

    def __str__(self) -> str:
        return f"{self.date} {self.part}"


class Enrollment(OmniModel):
    class Status(models.TextChoices):
        REGISTERED = "registered", _("Registered")
        WAITLISTED = "waitlisted", _("Waiting list")
        WITHDRAWN = "withdrawn", _("Withdrawn")
        PASSED = "passed", _("Passed")
        FAILED = "failed", _("Failed")
        NO_SHOW = "no_show", _("Absent")

    ACTIVE = ("registered", "waitlisted")

    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="enrollments")
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="enrollments")
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.REGISTERED)
    need = models.ForeignKey(TrainingNeed, null=True, blank=True, on_delete=models.SET_NULL, related_name="enrollments")
    enrolled_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    attendance_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    score = models.DecimalField(_("score"), max_digits=5, decimal_places=2, null=True, blank=True)
    hours = models.DecimalField(max_digits=6, decimal_places=1, default=Decimal("0"))
    withdrawn_reason = models.CharField(max_length=255, blank=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [models.UniqueConstraint(fields=["session", "employee"], name="trn_enrollment_unique")]

    def __str__(self) -> str:
        return f"{self.session} · {self.employee}"


class SlotAttendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = "present", _("Present")
        ABSENT = "absent", _("Absent")
        EXCUSED = "excused", _("Excused")

    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name="attendance")
    slot = models.ForeignKey(SessionSlot, on_delete=models.CASCADE, related_name="attendance")
    status = models.CharField(max_length=8, choices=Status.choices)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["enrollment", "slot"], name="trn_attendance_unique")]

    def __str__(self) -> str:
        return self.status


class SessionCost(OmniModel):
    class Nature(models.TextChoices):
        TUITION = "tuition", _("Tuition")
        TRAVEL = "travel", _("Travel")
        LODGING = "lodging", _("Lodging")
        ROOM = "room", _("Room")
        OTHER = "other", _("Other")

    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="costs")
    nature = models.CharField(_("nature"), max_length=8, choices=Nature.choices)
    planned = models.DecimalField(_("planned"), **MONEY)
    actual = models.DecimalField(_("actual"), **MONEY)
    funder = models.CharField(_("funder"), max_length=150, blank=True)
    funded = models.DecimalField(_("funded amount"), **MONEY)

    def __str__(self) -> str:
        return f"{self.session} · {self.nature}"


# ── SD08 Evaluations and certificates ───────────────────────────────────────────────────────
class Evaluation(OmniModel):
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name="evaluations")
    form = models.ForeignKey(EvaluationForm, on_delete=models.PROTECT, related_name="evaluations")
    kind = models.CharField(max_length=10, choices=EvaluationForm.Kind.choices)
    due_on = models.DateField()
    answers = models.JSONField(default=dict, blank=True)
    average = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    submitted_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    submitted_at = models.DateTimeField(null=True, blank=True)
    reminded = models.BooleanField(default=False, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["enrollment", "kind"], name="trn_evaluation_unique")]

    def __str__(self) -> str:
        return f"{self.enrollment} · {self.kind}"


class Certificate(OmniModel):
    enrollment = models.OneToOneField(Enrollment, on_delete=models.PROTECT, related_name="certificate")
    number = models.CharField(_("number"), max_length=40)
    issued_on = models.DateField(_("issued on"))
    content_hash = models.CharField(max_length=64)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "number"], name="trn_certificate_number_unique")]

    def __str__(self) -> str:
        return self.number


# ── SD09 Development plans ──────────────────────────────────────────────────────────────────
class DevelopmentPlan(OmniModel):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        DONE = "done", _("Done")

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="development_plans")
    title = models.CharField(_("title"), max_length=150)
    starts_on = models.DateField(_("start"))
    ends_on = models.DateField(_("end"), null=True, blank=True)
    status = models.CharField(max_length=6, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        ordering = ["-starts_on"]

    def __str__(self) -> str:
        return self.title


class DevelopmentAction(OmniModel):
    class Kind(models.TextChoices):
        TRAINING = "training", _("Training")
        MENTORING = "mentoring", _("Mentoring")
        ASSIGNMENT = "assignment", _("Assignment")
        READING = "reading", _("Self-study")

    class Status(models.TextChoices):
        TODO = "todo", _("To do")
        DONE = "done", _("Done")
        DROPPED = "dropped", _("Dropped")

    plan = models.ForeignKey(DevelopmentPlan, on_delete=models.CASCADE, related_name="actions")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    label = models.CharField(_("label"), max_length=255)
    skill = models.ForeignKey(Skill, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    target_level = models.PositiveSmallIntegerField(null=True, blank=True)
    course = models.ForeignKey(Course, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    due_on = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.TODO)
    need = models.ForeignKey(TrainingNeed, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["due_on", "created_at"]

    def __str__(self) -> str:
        return self.label
