"""Module 16 Workflows v0.2: approval circuits (versioned definitions, steps, conditional transitions), requests
and their step tasks, pieces, checklists, signatures, watchers, delegations, working calendar, external decisions,
and the trigger engine (event + conditions -> action). Inspired by Shelve (workflow_*, triggers, work_calendars)."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, unique_code

USER = settings.AUTH_USER_MODEL


# ── SD01 Referentials ──────────────────────────────────────────────────────────────────────────
class WorkflowCategory(VReference):
    """Family of circuits (purchases, HR, mail…): groups the catalogue offered to requesters."""

    class Meta(VReference.Meta):
        verbose_name = _("circuit category")
        verbose_name_plural = _("circuit categories")
        constraints = [unique_code("wf_category")]


class WorkCalendar(VModel):
    """Working days of the entity, used for every due date (RG07)."""
    name = models.CharField(_("name"), max_length=120, default="Calendrier principal")
    weekend_days = models.CharField(_("weekend days"), max_length=20, default="5,6",
                                    help_text=_("Days off of the week, 0 = Monday … 6 = Sunday, comma separated"))
    is_default = models.BooleanField(_("default calendar"), default=True)

    class Meta:
        verbose_name = _("working calendar")
        verbose_name_plural = _("working calendars")

    def __str__(self) -> str:
        return self.name


class Holiday(VModel):
    calendar = models.ForeignKey(WorkCalendar, on_delete=models.CASCADE, related_name="holidays",
                                 verbose_name=_("calendar"))
    date = models.DateField(_("date"))
    label = models.CharField(_("label"), max_length=120)

    class Meta:
        verbose_name = _("holiday")
        verbose_name_plural = _("holidays")
        ordering = ["date"]
        constraints = [models.UniqueConstraint(fields=["calendar", "date"], name="wf_holiday_unique")]

    def __str__(self) -> str:
        return f"{self.date} {self.label}"


# ── SD02 Definitions ───────────────────────────────────────────────────────────────────────────
class WorkflowDefinition(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PUBLISHED = "published", _("Published")
        RETIRED = "retired", _("Retired")

    class Visibility(models.TextChoices):
        ALL = "all", _("Everyone in the entity")
        UNITS = "units", _("Listed units only")

    FINAL = ("retired",)
    code = models.SlugField(_("code"), max_length=50)
    name = models.CharField(_("name"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    category = models.ForeignKey(WorkflowCategory, null=True, blank=True, on_delete=models.PROTECT,
                                 verbose_name=_("category"))
    version = models.PositiveIntegerField(_("version"), default=1, editable=False)
    previous = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                 editable=False, verbose_name=_("previous version"))
    form_schema = models.JSONField(_("form"), default=list, blank=True,
                                   help_text=_("Fields asked to the requester: [{name, label, type, required, "
                                               "options, sensitive}]"))
    bpmn_xml = models.TextField(_("BPMN diagram"), blank=True, help_text=_("BPMN 2.0 export of the visual editor"))
    visibility = models.CharField(_("visibility"), max_length=10, choices=Visibility.choices, default=Visibility.ALL)
    allowed_units = models.ManyToManyField("omni_core.Unit", blank=True, related_name="+",
                                           verbose_name=_("allowed units"))
    sla_days = models.PositiveIntegerField(_("target duration (working days)"), null=True, blank=True)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)
    published_at = models.DateTimeField(_("published at"), null=True, blank=True, editable=False)
    retired_at = models.DateTimeField(_("retired at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("circuit")
        verbose_name_plural = _("circuits")
        ordering = ["code", "-version"]
        constraints = [models.UniqueConstraint(fields=["entity", "code", "version"], name="wf_definition_version")]

    def __str__(self) -> str:
        return f"{self.name} (v{self.version})"


class WorkflowStep(VModel):
    class Kind(models.TextChoices):
        APPROVAL = "approval", _("Approval")
        TASK = "task", _("Task to do")
        SIGNATURE = "signature", _("Signature")
        NOTICE = "notice", _("Information (no decision)")

    class Assignment(models.TextChoices):
        USER = "user", _("A named person")
        UNIT = "unit", _("A unit (any member)")
        POSITION = "position", _("A position")
        REQUESTER_MANAGER = "manager", _("Unit above the requester's unit")
        REQUESTER = "requester", _("The requester")
        EXTERNAL = "external", _("An external person (link by e-mail)")

    definition = models.ForeignKey(WorkflowDefinition, on_delete=models.CASCADE, related_name="steps",
                                   verbose_name=_("circuit"))
    key = models.SlugField(_("key"), max_length=40)
    name = models.CharField(_("name"), max_length=120)
    order = models.PositiveIntegerField(_("order"), default=1)
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.APPROVAL)
    assignment = models.CharField(_("assigned to"), max_length=10, choices=Assignment.choices,
                                  default=Assignment.USER)
    assignee_user = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                      verbose_name=_("person"))
    assignee_unit = models.ForeignKey("omni_core.Unit", null=True, blank=True, on_delete=models.PROTECT,
                                      related_name="+", verbose_name=_("unit"))
    assignee_position = models.ForeignKey("omni_core.Position", null=True, blank=True, on_delete=models.PROTECT,
                                          related_name="+", verbose_name=_("position"))
    external_email = models.EmailField(_("external e-mail"), blank=True)
    due_days = models.PositiveIntegerField(_("time allowed (working days)"), null=True, blank=True)
    instructions = models.TextField(_("instructions"), blank=True)
    checklist = models.JSONField(_("checklist"), default=list, blank=True,
                                 help_text=_("[{label, required}] items to tick before deciding"))
    allow_delegation = models.BooleanField(_("delegation allowed"), default=True)

    class Meta:
        verbose_name = _("step")
        verbose_name_plural = _("steps")
        ordering = ["definition", "order"]
        constraints = [models.UniqueConstraint(fields=["definition", "key"], name="wf_step_key")]

    def __str__(self) -> str:
        return f"{self.order}. {self.name}"


class WorkflowTransition(VModel):
    """Exit of a step: on approval (or rejection), go to `target` (empty = end) when `condition` holds (RG08)."""

    class Outcome(models.TextChoices):
        APPROVED = "approved", _("On approval")
        REJECTED = "rejected", _("On rejection")

    definition = models.ForeignKey(WorkflowDefinition, on_delete=models.CASCADE, related_name="transitions",
                                   verbose_name=_("circuit"))
    source = models.ForeignKey(WorkflowStep, on_delete=models.CASCADE, related_name="exits", verbose_name=_("from"))
    target = models.ForeignKey(WorkflowStep, null=True, blank=True, on_delete=models.CASCADE, related_name="entries",
                               verbose_name=_("to (empty = end of the circuit)"))
    outcome = models.CharField(_("outcome"), max_length=10, choices=Outcome.choices, default=Outcome.APPROVED)
    name = models.CharField(_("name"), max_length=120, blank=True)
    condition = models.JSONField(_("condition"), default=list, blank=True,
                                 help_text=_("[{field, op, value}] all true; ops: eq ne gt gte lt lte in contains"))
    is_default = models.BooleanField(_("default exit"), default=False)
    order = models.PositiveIntegerField(_("order"), default=1)

    class Meta:
        verbose_name = _("transition")
        verbose_name_plural = _("transitions")
        ordering = ["source", "outcome", "order"]

    def __str__(self) -> str:
        return self.name or f"{self.source_id} → {self.target_id or 'fin'}"


# ── SD03 Requests ──────────────────────────────────────────────────────────────────────────────
class WorkflowInstance(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        IN_PROGRESS = "in_progress", _("In progress")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")
        CANCELLED = "cancelled", _("Cancelled")

    class Priority(models.TextChoices):
        LOW = "low", _("Low")
        NORMAL = "normal", _("Normal")
        HIGH = "high", _("High")
        URGENT = "urgent", _("Urgent")

    FINAL = ("approved", "rejected", "cancelled")
    number = models.CharField(_("reference"), max_length=40, blank=True, editable=False)
    definition = models.ForeignKey(WorkflowDefinition, on_delete=models.PROTECT, related_name="instances",
                                   verbose_name=_("circuit"))
    subject = models.CharField(_("subject"), max_length=200)
    data = models.JSONField(_("form values"), default=dict, blank=True)
    priority = models.CharField(_("priority"), max_length=8, choices=Priority.choices, default=Priority.NORMAL)
    requester = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                  editable=False, verbose_name=_("requester"))
    requester_unit = models.ForeignKey("omni_core.Unit", null=True, blank=True, on_delete=models.PROTECT,
                                       related_name="+", verbose_name=_("requester's unit"))
    source_type = models.CharField(_("about (type)"), max_length=80, blank=True)
    source_id = models.CharField(_("about (id)"), max_length=64, blank=True)
    source_label = models.CharField(_("about"), max_length=200, blank=True)
    current_step = models.ForeignKey("StepTask", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                     editable=False, verbose_name=_("current step"))
    due_on = models.DateField(_("target date"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)
    submitted_at = models.DateTimeField(_("submitted at"), null=True, blank=True, editable=False)
    decided_at = models.DateTimeField(_("decided at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("request")
        verbose_name_plural = _("requests")
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"{self.number or '#' + str(self.pk)} {self.subject}"


class StepTask(VModel):
    """One step of one request: who must act, until when, and the decision."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Waiting")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")
        DONE = "done", _("Done")
        SKIPPED = "skipped", _("Skipped")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("approved", "rejected", "done", "skipped", "cancelled")
    instance = models.ForeignKey(WorkflowInstance, on_delete=models.CASCADE, related_name="tasks",
                                 verbose_name=_("request"))
    step = models.ForeignKey(WorkflowStep, on_delete=models.PROTECT, related_name="+", verbose_name=_("step"))
    order = models.PositiveIntegerField(_("rank"), default=1)
    assignee_user = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                      verbose_name=_("assigned to"))
    assignee_unit = models.ForeignKey("omni_core.Unit", null=True, blank=True, on_delete=models.PROTECT,
                                      related_name="+", verbose_name=_("assigned unit"))
    acting_for = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                   verbose_name=_("on behalf of (delegation)"))
    external_email = models.EmailField(_("external e-mail"), blank=True)
    due_on = models.DateField(_("due on"), null=True, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PENDING,
                              editable=False)
    decided_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                   editable=False, verbose_name=_("decided by"))
    decided_at = models.DateTimeField(_("decided at"), null=True, blank=True, editable=False)
    comment = models.TextField(_("comment"), blank=True)
    reminders_sent = models.PositiveIntegerField(_("reminders sent"), default=0, editable=False)
    last_reminded_on = models.DateField(_("last reminder"), null=True, blank=True, editable=False)
    escalated_at = models.DateTimeField(_("escalated at"), null=True, blank=True, editable=False)
    reminder_task_id = models.CharField(_("reminder task"), max_length=64, blank=True, editable=False)

    class Meta:
        verbose_name = _("step task")
        verbose_name_plural = _("step tasks")
        ordering = ["instance", "order", "id"]

    def __str__(self) -> str:
        return f"{self.instance} · {self.step.name}"


class InstanceItem(VModel):
    """Piece of a request (file, link or note), versioned (T7)."""

    class Kind(models.TextChoices):
        FILE = "file", _("File")
        LINK = "link", _("Link")
        NOTE = "note", _("Note")

    instance = models.ForeignKey(WorkflowInstance, on_delete=models.CASCADE, related_name="items",
                                 verbose_name=_("request"))
    kind = models.CharField(_("kind"), max_length=6, choices=Kind.choices, default=Kind.FILE)
    name = models.CharField(_("name"), max_length=200)
    file = models.FileField(_("file"), upload_to="workflows/%Y/%m", blank=True)
    url = models.URLField(_("link"), blank=True)
    note = models.TextField(_("note"), blank=True)
    mime_type = models.CharField(_("type"), max_length=120, blank=True, editable=False)
    size = models.PositiveBigIntegerField(_("size (bytes)"), default=0, editable=False)
    sha256 = models.CharField(_("SHA-256"), max_length=64, blank=True, editable=False)
    version = models.PositiveIntegerField(_("version"), default=1, editable=False)
    previous = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                 verbose_name=_("replaces"))
    is_current = models.BooleanField(_("current version"), default=True, editable=False)
    step_key = models.CharField(_("added at step"), max_length=40, blank=True, editable=False)

    class Meta:
        verbose_name = _("piece")
        verbose_name_plural = _("pieces")
        ordering = ["instance", "name", "-version"]

    def __str__(self) -> str:
        return f"{self.name} v{self.version}"


class ChecklistItem(VModel):
    task = models.ForeignKey(StepTask, on_delete=models.CASCADE, related_name="checklist",
                             verbose_name=_("step task"))
    label = models.CharField(_("label"), max_length=200)
    is_required = models.BooleanField(_("required"), default=True)
    is_done = models.BooleanField(_("done"), default=False, editable=False)
    done_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                editable=False, verbose_name=_("done by"))
    done_at = models.DateTimeField(_("done at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("checklist item")
        verbose_name_plural = _("checklist items")
        ordering = ["task", "id"]

    def __str__(self) -> str:
        return self.label


class Signature(VModel):
    """Signature given in a signature step (T8): signer, date, digest of the pieces signed, refusal reason."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Waiting")
        SIGNED = "signed", _("Signed")
        REFUSED = "refused", _("Refused")
        REVOKED = "revoked", _("Revoked")

    task = models.ForeignKey(StepTask, on_delete=models.CASCADE, related_name="signatures",
                             verbose_name=_("step task"))
    signer = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+", verbose_name=_("signer"))
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.PENDING,
                              editable=False)
    digest = models.CharField(_("digest of the pieces"), max_length=64, blank=True, editable=False)
    comment = models.CharField(_("comment"), max_length=500, blank=True)
    decided_at = models.DateTimeField(_("decided at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("signature")
        verbose_name_plural = _("signatures")

    def __str__(self) -> str:
        return f"{self.signer} · {self.get_status_display()}"


class Watcher(VModel):
    instance = models.ForeignKey(WorkflowInstance, on_delete=models.CASCADE, related_name="watchers",
                                 verbose_name=_("request"))
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="+", verbose_name=_("person"))

    class Meta:
        verbose_name = _("watcher")
        verbose_name_plural = _("watchers")
        constraints = [models.UniqueConstraint(fields=["instance", "user"], name="wf_watcher_unique")]

    def __str__(self) -> str:
        return str(self.user)


class InstanceEvent(VModel):
    """Business journal of a request, readable by its actors (submitted, decided, delegated, reminded…)."""
    instance = models.ForeignKey(WorkflowInstance, on_delete=models.CASCADE, related_name="journal",
                                 verbose_name=_("request"))
    task = models.ForeignKey(StepTask, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                             verbose_name=_("step task"))
    user = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("by"))
    action = models.CharField(_("action"), max_length=40)
    message = models.TextField(_("message"), blank=True)
    at = models.DateTimeField(_("at"), auto_now_add=True)

    class Meta:
        verbose_name = _("journal entry")
        verbose_name_plural = _("journal")
        ordering = ["instance", "at", "id"]

    def __str__(self) -> str:
        return f"{self.at:%Y-%m-%d %H:%M} {self.action}"


# ── SD04 Delegations and external decisions ───────────────────────────────────────────────────
class Delegation(VModel):
    """Interim (T10): between two dates, the tasks of `delegator` go to `delegate` (RG13)."""
    delegator = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+", verbose_name=_("absent person"))
    delegate = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+", verbose_name=_("replaced by"))
    starts_on = models.DateField(_("from"))
    ends_on = models.DateField(_("to"))
    definition = models.ForeignKey(WorkflowDefinition, null=True, blank=True, on_delete=models.CASCADE,
                                   verbose_name=_("only for the circuit"))
    reason = models.CharField(_("reason"), max_length=200, blank=True)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("delegation")
        verbose_name_plural = _("delegations")
        ordering = ["-starts_on"]

    def __str__(self) -> str:
        return f"{self.delegator} → {self.delegate} ({self.starts_on} – {self.ends_on})"


class ExternalToken(VModel):
    """Single-use link sent to an external decider (RG14); only the hash of the token is kept."""
    task = models.ForeignKey(StepTask, on_delete=models.CASCADE, related_name="tokens", verbose_name=_("step task"))
    email = models.EmailField(_("e-mail"))
    token_hash = models.CharField(_("token hash"), max_length=64, unique=True, editable=False)
    expires_at = models.DateTimeField(_("expires at"), editable=False)
    used_at = models.DateTimeField(_("used at"), null=True, blank=True, editable=False)
    decision = models.CharField(_("decision"), max_length=10, blank=True, editable=False)

    class Meta:
        verbose_name = _("external link")
        verbose_name_plural = _("external links")

    def __str__(self) -> str:
        return self.email


# ── SD05 Trigger engine ───────────────────────────────────────────────────────────────────────
class Trigger(VModel):
    """When `event` is published and the conditions hold, run the action (RG16–RG18)."""

    class Mode(models.TextChoices):
        ALL = "all", _("All conditions")
        ANY = "any", _("At least one condition")

    class Action(models.TextChoices):
        START_WORKFLOW = "start_workflow", _("Start a circuit")
        CREATE_TASK = "create_task", _("Create a task")
        LOG = "log", _("Record in the journal only")

    name = models.CharField(_("name"), max_length=150)
    description = models.TextField(_("description"), blank=True)
    event = models.CharField(_("event"), max_length=120, help_text=_("e.g. purchases.order.confirmed"))
    mode = models.CharField(_("conditions"), max_length=4, choices=Mode.choices, default=Mode.ALL)
    conditions = models.JSONField(_("conditions"), default=list, blank=True,
                                  help_text=_("[{field, op, value}] on the event payload"))
    unless = models.JSONField(_("unless"), default=list, blank=True, help_text=_("Conditions that cancel the run"))
    action = models.CharField(_("action"), max_length=16, choices=Action.choices, default=Action.START_WORKFLOW)
    definition = models.ForeignKey(WorkflowDefinition, null=True, blank=True, on_delete=models.PROTECT,
                                   verbose_name=_("circuit to start"))
    config = models.JSONField(_("action settings"), default=dict, blank=True,
                              help_text=_("subject, title, assignee_id, due_days… ({field} placeholders allowed)"))
    is_enabled = models.BooleanField(_("enabled"), default=True)
    order = models.PositiveIntegerField(_("order"), default=1)
    version = models.PositiveIntegerField(_("version"), default=1, editable=False)
    run_count = models.PositiveIntegerField(_("runs"), default=0, editable=False)
    last_run_at = models.DateTimeField(_("last run"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("trigger")
        verbose_name_plural = _("triggers")
        ordering = ["order", "name"]

    def __str__(self) -> str:
        return self.name


class TriggerVersion(VModel):
    trigger = models.ForeignKey(Trigger, on_delete=models.CASCADE, related_name="versions",
                                verbose_name=_("trigger"))
    version = models.PositiveIntegerField(_("version"))
    snapshot = models.JSONField(_("snapshot"), default=dict)

    class Meta:
        verbose_name = _("trigger version")
        verbose_name_plural = _("trigger versions")
        ordering = ["trigger", "-version"]

    def __str__(self) -> str:
        return f"{self.trigger} v{self.version}"


class TriggerRun(VModel):
    class Status(models.TextChoices):
        DONE = "done", _("Done")
        SKIPPED = "skipped", _("Conditions not met")
        FAILED = "failed", _("Failed")

    trigger = models.ForeignKey(Trigger, on_delete=models.CASCADE, related_name="runs", verbose_name=_("trigger"))
    event = models.CharField(_("event"), max_length=120)
    object_id = models.CharField(_("object"), max_length=64, blank=True)
    status = models.CharField(_("result"), max_length=8, choices=Status.choices)
    output = models.TextField(_("output"), blank=True)
    at = models.DateTimeField(_("at"), auto_now_add=True)

    class Meta:
        verbose_name = _("trigger run")
        verbose_name_plural = _("trigger runs")
        ordering = ["-at", "-id"]

    def __str__(self) -> str:
        return f"{self.trigger} {self.at:%Y-%m-%d %H:%M} {self.status}"
