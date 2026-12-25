"""Models of module 117 (docs/06-classes.md). States change only through `services`."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, OmniReferenceModel, Unit

USER = settings.AUTH_USER_MODEL
MONEY = {"max_digits": 16, "decimal_places": 2}


class Kind(models.TextChoices):
    LITIGATION = "litigation", _("Litigation")
    PRE_LITIGATION = "pre_litigation", _("Pre-litigation")
    ADVICE = "advice", _("Legal advice")
    REGULATORY = "regulatory", _("Regulatory")


class MatterType(OmniReferenceModel):
    """T1 — the type carries the nature, the number prefix and the review period."""
    prefix = models.CharField(max_length=6)
    kind = models.CharField(max_length=14, choices=Kind.choices, default=Kind.LITIGATION)
    review_days = models.PositiveIntegerField(null=True, blank=True)

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("matter type")

    def in_use(self) -> bool:
        return self.matters.exists()


class Jurisdiction(OmniReferenceModel):
    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("jurisdiction")

    def in_use(self) -> bool:
        return self.matters.exists() or self.hearings.exists()


class DeadlineRule(OmniReferenceModel):
    """F06 — a procedural time limit the lawyer picks: duration counted from a trigger date (pack pays or admin)."""
    class Unit(models.TextChoices):
        DAYS = "days", _("Calendar days")
        WORKING_DAYS = "working_days", _("Working days")
        MONTHS = "months", _("Months")

    kind = models.CharField(max_length=10, default="other")
    duration = models.PositiveIntegerField()
    unit = models.CharField(max_length=12, choices=Unit.choices, default=Unit.DAYS)
    trigger = models.CharField(max_length=120, blank=True, help_text=_("Event the time limit runs from"))
    extend_to_working_day = models.BooleanField(default=True)
    legal_basis = models.CharField(max_length=200, blank=True)

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("deadline rule")

    def in_use(self) -> bool:
        return self.deadlines.exists()


class Matter(OmniModel):
    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        OPEN = "open", _("Open")
        SUSPENDED = "suspended", _("Suspended")
        CLOSED = "closed", _("Closed")
        CANCELLED = "cancelled", _("Cancelled")

    class Role(models.TextChoices):
        PLAINTIFF = "plaintiff", _("Plaintiff")
        DEFENDANT = "defendant", _("Defendant")
        OTHER = "other", _("Other")

    class Risk(models.TextChoices):
        REMOTE = "remote", _("Remote")
        POSSIBLE = "possible", _("Possible")
        PROBABLE = "probable", _("Probable")

    class Outcome(models.TextChoices):
        WON = "won", _("Won")
        LOST = "lost", _("Lost")
        SETTLED = "settled", _("Settled")
        WITHDRAWN = "withdrawn", _("Withdrawn")
        ADVICE_GIVEN = "advice_given", _("Advice given")
        DROPPED = "dropped", _("No further action")

    OPEN = (Status.REQUESTED, Status.OPEN, Status.SUSPENDED)
    ACTIVE = (Status.OPEN, Status.SUSPENDED)

    number = models.CharField(max_length=30)
    type = models.ForeignKey(MatterType, on_delete=models.PROTECT, related_name="matters")
    kind = models.CharField(max_length=14, choices=Kind.choices)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    owner = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    requester = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    members = models.ManyToManyField(USER, blank=True, related_name="+")
    confidential = models.BooleanField(default=False)
    jurisdiction = models.ForeignKey(Jurisdiction, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="matters")
    court_reference = models.CharField(max_length=80, blank=True)
    our_role = models.CharField(max_length=10, choices=Role.choices, default=Role.OTHER)
    claimed_amount = models.DecimalField(**MONEY, default=0)
    currency = models.CharField(max_length=3)
    risk = models.CharField(max_length=8, choices=Risk.choices, default=Risk.POSSIBLE)
    provision_amount = models.DecimalField(**MONEY, default=0)
    next_review_on = models.DateField(null=True, blank=True)
    wanted_by = models.DateField(null=True, blank=True)
    advice = models.TextField(blank=True)
    outcome = models.CharField(max_length=12, choices=Outcome.choices, blank=True)
    outcome_amount = models.DecimalField(**MONEY, null=True, blank=True)
    summary = models.TextField(blank=True)
    status_reason = models.TextField(blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    last_review_reminder = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], name="legal_matter_number"),
            models.CheckConstraint(condition=Q(claimed_amount__gte=0) & Q(provision_amount__gte=0),
                                   name="legal_amounts_positive"),
            models.CheckConstraint(condition=~Q(status="closed") | ~Q(outcome=""), name="legal_closed_outcome"),
        ]
        indexes = [models.Index(fields=["entity", "status"])]

    def __str__(self):
        return f"{self.number} {self.title}"


class MatterParty(OmniModel):
    class Role(models.TextChoices):
        OPPONENT = "opponent", _("Opposing party")
        OUR_COUNSEL = "our_counsel", _("Our counsel")
        OPPOSING_COUNSEL = "opposing_counsel", _("Opposing counsel")
        BAILIFF = "bailiff", _("Bailiff")
        EXPERT = "expert", _("Expert")
        WITNESS = "witness", _("Witness")
        OTHER = "other", _("Other")

    matter = models.ForeignKey(Matter, on_delete=models.CASCADE, related_name="parties")
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    role = models.CharField(max_length=16, choices=Role.choices)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["role", "created_at"]
        constraints = [models.UniqueConstraint(fields=["matter", "contact", "role"], name="legal_party_unique")]


class MatterNote(OmniModel):
    matter = models.ForeignKey(Matter, on_delete=models.CASCADE, related_name="notes")
    author = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    at = models.DateTimeField()
    text = models.TextField()
    internal = models.BooleanField(default=True)
    automatic = models.BooleanField(default=False)

    class Meta:
        ordering = ["-at"]


class Hearing(OmniModel):
    class Kind(models.TextChoices):
        HEARING = "hearing", _("Hearing")
        PRE_TRIAL = "pre_trial", _("Pre-trial conference")
        DELIBERATION = "deliberation", _("Deliberation")
        EXPERTISE = "expertise", _("Expertise")
        MEDIATION = "mediation", _("Mediation")

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", _("Scheduled")
        HELD = "held", _("Held")
        POSTPONED = "postponed", _("Postponed")
        CANCELLED = "cancelled", _("Cancelled")

    matter = models.ForeignKey(Matter, on_delete=models.CASCADE, related_name="hearings")
    starts_at = models.DateTimeField()
    jurisdiction = models.ForeignKey(Jurisdiction, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="hearings")
    room = models.CharField(max_length=120, blank=True)
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.HEARING)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SCHEDULED)
    report = models.TextField(blank=True)
    reason = models.TextField(blank=True)
    postponed_to = models.OneToOneField("self", null=True, blank=True, on_delete=models.SET_NULL,
                                        related_name="postponed_from")
    last_reminder = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["starts_at"]


class Deadline(OmniModel):
    class Kind(models.TextChoices):
        APPEAL = "appeal", _("Appeal")
        OPPOSITION = "opposition", _("Opposition")
        CASSATION = "cassation", _("Cassation")
        SUBMISSION = "submission", _("Submission")
        PAYMENT = "payment", _("Payment")
        OTHER = "other", _("Other")

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        DONE = "done", _("Done")
        DROPPED = "dropped", _("Dropped")

    matter = models.ForeignKey(Matter, on_delete=models.CASCADE, related_name="deadlines")
    title = models.CharField(max_length=200)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.OTHER)
    rule = models.ForeignKey(DeadlineRule, null=True, blank=True, on_delete=models.PROTECT, related_name="deadlines")
    start_on = models.DateField(null=True, blank=True)
    due_on = models.DateField()
    owner = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=7, choices=Status.choices, default=Status.OPEN)
    done_on = models.DateField(null=True, blank=True)
    reason = models.TextField(blank=True)
    last_reminder = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["due_on"]


class Cost(OmniModel):
    class Kind(models.TextChoices):
        FEES = "fees", _("Lawyer fees")
        COURT = "court", _("Court fees")
        BAILIFF = "bailiff", _("Bailiff")
        EXPERT = "expert", _("Expert")
        DAMAGES = "damages", _("Damages")
        SETTLEMENT = "settlement", _("Settlement")
        OTHER = "other", _("Other")

    matter = models.ForeignKey(Matter, on_delete=models.CASCADE, related_name="costs")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    amount = models.DecimalField(**MONEY)
    spent_on = models.DateField()
    supplier = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="+")
    reference = models.CharField(max_length=80, blank=True)
    paid = models.BooleanField(default=False)
    label = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-spent_on"]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="legal_cost_positive")]
