"""CRM (module 142): sales teams and territories, leads with scoring, assignment and duplicate detection,
accounts by email domain, opportunities on configurable pipelines, activities, follow-up sequences, lead
capture forms and sales targets (docs/06-classes.md). Accounts and people are module-9 contacts (never copied)."""

from __future__ import annotations

import secrets
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, currency, money

PCT = {"max_digits": 5, "decimal_places": 2}


def _user(verbose: str, **kw) -> models.ForeignKey:
    return models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                             related_name="+", verbose_name=_(verbose), **kw)


def _contact(verbose: str) -> models.ForeignKey:
    return models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                             related_name="+", verbose_name=_(verbose))


def _token() -> str:
    return secrets.token_urlsafe(18)


# ── SD01 Sales organisation ───────────────────────────────────────────────────────────────────


class Territory(VReference):
    """Area served by a team: countries (ISO codes) and cities; matches the lead's address (RG04)."""

    countries = models.JSONField(_("countries"), default=list, blank=True, help_text=_("ISO 3166-1 codes, e.g. CM"))
    cities = models.JSONField(_("cities"), default=list, blank=True)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="crm_territory_code")]


class SalesTeam(VReference):
    leader = _user("team leader")
    territory = models.ForeignKey(Territory, null=True, blank=True, on_delete=models.PROTECT, related_name="teams",
                                  verbose_name=_("territory"))
    assignment = models.CharField(_("assignment"), max_length=12, default="round_robin", choices=[
        ("round_robin", _("Round robin")), ("weighted", _("Weighted round robin")), ("manual", _("Manual"))])
    last_assigned = _user("last assigned")

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="crm_team_code")]


class TeamMember(VModel):
    team = models.ForeignKey(SalesTeam, on_delete=models.CASCADE, related_name="members", verbose_name=_("team"))
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("salesperson"))
    weight = models.PositiveSmallIntegerField(_("weight"), default=1, help_text=_("Share of leads (weighted)"))
    max_open_leads = models.PositiveIntegerField(_("max open leads"), default=0, help_text=_("0 = no limit"))
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["team", "user"], name="crm_team_member")]

    def __str__(self) -> str:
        return str(self.user)


# ── SD02 References ───────────────────────────────────────────────────────────────────────────


class LeadSource(VReference):
    """Where a lead comes from: website form, referral, trade show, campaign, phone…"""

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="crm_source_code")]


class LostReason(VReference):
    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="crm_lost_code")]


class ActivityType(VReference):
    """Call, meeting, email, follow-up, demo (T1): default delay and icon."""

    default_days = models.PositiveSmallIntegerField(_("default delay (days)"), default=2)
    icon = models.CharField(_("icon"), max_length=40, blank=True)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="crm_activity_type_code")]


class ScoringRule(VReference):
    """One rule of the lead score (RG03): points when a field matches."""

    class Op(models.TextChoices):
        FILLED = "filled", _("is filled")
        EQUALS = "equals", _("equals")
        CONTAINS = "contains", _("contains")
        GTE = "gte", _("greater or equal")

    field = models.CharField(_("lead field"), max_length=40, choices=[
        ("email", _("Email")), ("phone", _("Phone")), ("company_name", _("Company")), ("job_title", _("Job title")),
        ("country", _("Country")), ("city", _("City")), ("source", _("Source code")),
        ("expected_revenue", _("Expected revenue")), ("activities", _("Activities done")),
        ("website", _("Website"))])
    operator = models.CharField(_("operator"), max_length=10, choices=Op.choices, default=Op.FILLED)
    value = models.CharField(_("value"), max_length=120, blank=True)
    points = models.SmallIntegerField(_("points"), default=10)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="crm_scoring_code")]


# ── SD03 Pipelines ────────────────────────────────────────────────────────────────────────────


class Pipeline(VReference):
    is_default = models.BooleanField(_("default pipeline"), default=False)
    team = models.ForeignKey(SalesTeam, null=True, blank=True, on_delete=models.PROTECT, related_name="pipelines",
                             verbose_name=_("team"))
    rotting_days = models.PositiveSmallIntegerField(_("stalled after (days)"), default=0,
                                                    help_text=_("0 = module setting P07"))

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="crm_pipeline_code")]


class Stage(VReference):
    class Kind(models.TextChoices):
        OPEN = "open", _("Open")
        WON = "won", _("Won")
        LOST = "lost", _("Lost")

    pipeline = models.ForeignKey(Pipeline, on_delete=models.CASCADE, related_name="stages",
                                 verbose_name=_("pipeline"))
    kind = models.CharField(_("kind"), max_length=6, choices=Kind.choices, default=Kind.OPEN)
    probability = models.DecimalField(_("probability (%)"), default=Decimal("10"), **PCT)
    rotting_days = models.PositiveSmallIntegerField(_("stalled after (days)"), default=0,
                                                    help_text=_("0 = pipeline value"))
    checklist = models.JSONField(_("exit checklist"), default=list, blank=True,
                                 help_text=_("Fields required to leave the stage, e.g. [\"amount\", \"contact\"]"))

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "pipeline", "code"], name="crm_stage_code")]


# ── SD04 Leads ────────────────────────────────────────────────────────────────────────────────


class Lead(VModel):
    class Rating(models.TextChoices):
        COLD = "cold", _("Cold")
        WARM = "warm", _("Warm")
        HOT = "hot", _("Hot")

    FINAL = ("converted", "disqualified")

    number = models.CharField(_("number"), max_length=40, blank=True)
    title = models.CharField(_("subject"), max_length=200)
    contact_name = models.CharField(_("contact name"), max_length=150, blank=True)
    job_title = models.CharField(_("job title"), max_length=120, blank=True)
    company_name = models.CharField(_("company"), max_length=200, blank=True)
    email = models.EmailField(_("email"), blank=True)
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    website = models.CharField(_("website"), max_length=200, blank=True)
    city = models.CharField(_("city"), max_length=120, blank=True)
    country = models.CharField(_("country"), max_length=2, blank=True)
    source = models.ForeignKey(LeadSource, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("source"))
    campaign_ref = models.CharField(_("campaign"), max_length=120, blank=True,
                                    help_text=_("Marketing campaign code or UTM campaign"))
    expected_revenue = money("expected revenue")
    currency = currency()
    description = models.TextField(_("description"), blank=True)
    team = models.ForeignKey(SalesTeam, null=True, blank=True, on_delete=models.PROTECT, related_name="leads",
                             verbose_name=_("team"))
    owner = _user("salesperson")
    score = models.SmallIntegerField(_("score"), default=0)
    rating = models.CharField(_("rating"), max_length=5, choices=Rating.choices, default=Rating.COLD)
    duplicate_of = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                     verbose_name=_("possible duplicate of"))
    contact = _contact("contact")
    account = _contact("account")
    opportunity = models.ForeignKey("Opportunity", null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="+", verbose_name=_("opportunity"))
    consent = models.BooleanField(_("marketing consent"), default=False)
    last_activity_at = models.DateTimeField(_("last activity"), null=True, blank=True)
    status = models.CharField(_("status"), max_length=14, default="new", choices=[
        ("new", _("New")), ("contacted", _("Contacted")), ("qualified", _("Qualified")),
        ("converted", _("Converted")), ("disqualified", _("Disqualified"))])
    status_reason = models.CharField(_("reason"), max_length=255, blank=True)
    qualified_at = models.DateTimeField(_("qualified at"), null=True, blank=True)
    converted_at = models.DateTimeField(_("converted at"), null=True, blank=True)

    class Meta:
        verbose_name = _("lead")
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["entity", "email"]), models.Index(fields=["entity", "status"])]

    def __str__(self) -> str:
        return self.number or self.title


class DuplicateCandidate(VModel):
    """A pair of leads that look alike (RG05), waiting for a merge or a dismissal."""

    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="+", verbose_name=_("lead"))
    other = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="+", verbose_name=_("similar lead"))
    reason = models.CharField(_("match"), max_length=20, choices=[
        ("email", _("Same email")), ("phone", _("Same phone")), ("name", _("Same name and company"))])
    status = models.CharField(_("status"), max_length=10, default="open", choices=[
        ("open", _("To review")), ("merged", _("Merged")), ("dismissed", _("Not a duplicate"))])

    class Meta:
        constraints = [models.UniqueConstraint(fields=["lead", "other"], name="crm_duplicate_pair")]


class AccountDomain(VModel):
    """Email domain of an account (RG08): a new contact or lead with this domain is linked to it."""

    account = models.ForeignKey("omni_contacts.Contact", on_delete=models.CASCADE, related_name="+",
                                verbose_name=_("account"))
    domain = models.CharField(_("domain"), max_length=120)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "domain"], name="crm_account_domain")]

    def __str__(self) -> str:
        return self.domain


# ── SD05 Opportunities ────────────────────────────────────────────────────────────────────────


class Opportunity(VModel):
    FINAL = ("won", "lost")

    number = models.CharField(_("number"), max_length=40, blank=True)
    name = models.CharField(_("name"), max_length=200)
    account = _contact("account")
    contact = _contact("contact")
    pipeline = models.ForeignKey(Pipeline, on_delete=models.PROTECT, related_name="opportunities",
                                 verbose_name=_("pipeline"))
    stage = models.ForeignKey(Stage, on_delete=models.PROTECT, related_name="opportunities", verbose_name=_("stage"))
    amount = money("amount")
    currency = currency()
    probability = models.DecimalField(_("probability (%)"), default=Decimal("10"), **PCT)
    weighted_amount = money("weighted amount")
    expected_close = models.DateField(_("expected closing"), null=True, blank=True)
    team = models.ForeignKey(SalesTeam, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("team"))
    owner = _user("salesperson")
    lead = models.ForeignKey(Lead, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                             verbose_name=_("lead"))
    source = models.ForeignKey(LeadSource, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("source"))
    campaign_ref = models.CharField(_("campaign"), max_length=120, blank=True)
    priority = models.PositiveSmallIntegerField(_("priority"), default=1, choices=[
        (0, _("Low")), (1, _("Normal")), (2, _("High")), (3, _("Very high"))])
    description = models.TextField(_("description"), blank=True)
    stage_changed_at = models.DateTimeField(_("in stage since"), null=True, blank=True)
    next_activity_on = models.DateField(_("next activity"), null=True, blank=True)
    is_stalled = models.BooleanField(_("stalled"), default=False)
    lost_reason = models.ForeignKey(LostReason, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                    verbose_name=_("lost reason"))
    competitor = models.CharField(_("competitor"), max_length=120, blank=True)
    quote = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="+", verbose_name=_("quote"))
    status = models.CharField(_("status"), max_length=6, default="open", choices=[
        ("open", _("Open")), ("won", _("Won")), ("lost", _("Lost"))])
    status_reason = models.CharField(_("reason"), max_length=255, blank=True)
    closed_on = models.DateField(_("closed on"), null=True, blank=True)

    class Meta:
        verbose_name = _("opportunity")
        verbose_name_plural = _("opportunities")
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["entity", "status", "stage"])]

    def __str__(self) -> str:
        return self.number or self.name


class OpportunityLine(VModel):
    opportunity = models.ForeignKey(Opportunity, on_delete=models.CASCADE, related_name="lines",
                                    verbose_name=_("opportunity"))
    product = models.ForeignKey("omni_products.Product", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("product"))
    label = models.CharField(_("label"), max_length=200, blank=True)
    quantity = models.DecimalField(_("quantity"), max_digits=12, decimal_places=3, default=Decimal("1"))
    unit_price = money("unit price")
    discount_percent = models.DecimalField(_("discount (%)"), default=Decimal("0"), **PCT)
    tax_rate = models.DecimalField(_("tax rate (%)"), default=Decimal("0"), **PCT)
    subtotal = money("subtotal")

    def __str__(self) -> str:
        return self.label


class StageChange(VModel):
    """History of stage moves (RG10): conversion per stage and time spent in each stage."""

    opportunity = models.ForeignKey(Opportunity, on_delete=models.CASCADE, related_name="moves",
                                    verbose_name=_("opportunity"))
    from_stage = models.ForeignKey(Stage, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                   verbose_name=_("from"))
    to_stage = models.ForeignKey(Stage, on_delete=models.PROTECT, related_name="+", verbose_name=_("to"))
    days_in_stage = models.PositiveIntegerField(_("days in previous stage"), default=0)
    amount = money("amount at the move")

    class Meta:
        ordering = ["-created_at"]


class SalesTarget(VModel):
    """Monthly target of a salesperson or a team (R05)."""

    user = _user("salesperson")
    team = models.ForeignKey(SalesTeam, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("team"))
    year = models.PositiveSmallIntegerField(_("year"))
    month = models.PositiveSmallIntegerField(_("month"))
    amount = money("target amount")
    achieved = money("achieved")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "user", "team", "year", "month"],
                                               name="crm_target_period")]


# ── SD06 Activities ───────────────────────────────────────────────────────────────────────────


class Activity(VModel):
    type = models.ForeignKey(ActivityType, on_delete=models.PROTECT, related_name="+", verbose_name=_("type"))
    subject = models.CharField(_("subject"), max_length=200)
    due_on = models.DateField(_("due on"))
    due_time = models.TimeField(_("time"), null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(_("duration (min)"), default=0)
    owner = _user("assigned to")
    lead = models.ForeignKey(Lead, null=True, blank=True, on_delete=models.CASCADE, related_name="activities",
                             verbose_name=_("lead"))
    opportunity = models.ForeignKey(Opportunity, null=True, blank=True, on_delete=models.CASCADE,
                                    related_name="activities", verbose_name=_("opportunity"))
    contact = _contact("contact")
    note = models.TextField(_("notes"), blank=True)
    outcome = models.CharField(_("outcome"), max_length=255, blank=True)
    enrollment = models.ForeignKey("Enrollment", null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+", verbose_name=_("sequence"))
    done_at = models.DateTimeField(_("done at"), null=True, blank=True)
    status = models.CharField(_("status"), max_length=10, default="planned", choices=[
        ("planned", _("Planned")), ("done", _("Done")), ("cancelled", _("Cancelled"))])
    status_reason = models.CharField(_("reason"), max_length=255, blank=True)

    class Meta:
        verbose_name = _("activity")
        verbose_name_plural = _("activities")
        ordering = ["due_on", "due_time"]

    def __str__(self) -> str:
        return self.subject


# ── SD07 Sequences ────────────────────────────────────────────────────────────────────────────


class Sequence(VReference):
    """Follow-up cadence: steps that create activities (call D+0, email D+2, call D+5…)."""

    stop_on_reply = models.BooleanField(_("stop when the prospect answers"), default=True)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="crm_sequence_code")]


class SequenceStep(VModel):
    sequence = models.ForeignKey(Sequence, on_delete=models.CASCADE, related_name="steps",
                                 verbose_name=_("sequence"))
    position = models.PositiveSmallIntegerField(_("step"), default=1)
    delay_days = models.PositiveSmallIntegerField(_("days after previous step"), default=0)
    activity_type = models.ForeignKey(ActivityType, on_delete=models.PROTECT, related_name="+",
                                      verbose_name=_("activity type"))
    subject = models.CharField(_("subject"), max_length=200)
    template = models.TextField(_("message template"), blank=True,
                                help_text=_("Variables: {{ name }}, {{ company }}, {{ owner }}"))

    class Meta:
        ordering = ["sequence", "position"]
        constraints = [models.UniqueConstraint(fields=["sequence", "position"], name="crm_sequence_step")]

    def __str__(self) -> str:
        return f"{self.position}. {self.subject}"


class Enrollment(VModel):
    sequence = models.ForeignKey(Sequence, on_delete=models.PROTECT, related_name="enrollments",
                                 verbose_name=_("sequence"))
    lead = models.ForeignKey(Lead, null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                             verbose_name=_("lead"))
    opportunity = models.ForeignKey(Opportunity, null=True, blank=True, on_delete=models.CASCADE,
                                    related_name="+", verbose_name=_("opportunity"))
    current_step = models.PositiveSmallIntegerField(_("current step"), default=0)
    next_due_on = models.DateField(_("next step on"), null=True, blank=True)
    status = models.CharField(_("status"), max_length=10, default="active", choices=[
        ("active", _("Active")), ("finished", _("Finished")), ("stopped", _("Stopped"))])
    status_reason = models.CharField(_("reason"), max_length=255, blank=True)

    def __str__(self) -> str:
        return f"{self.sequence} — {self.lead or self.opportunity}"


# ── SD08 Lead capture ─────────────────────────────────────────────────────────────────────────


class CaptureForm(VReference):
    """Web form embedded on a website (RG16): each submission creates a lead."""

    token = models.CharField(_("public key"), max_length=40, default=_token, editable=False, unique=True)
    fields_spec = models.JSONField(_("fields"), default=list, blank=True,
                                   help_text=_("e.g. [\"contact_name\", \"email\", \"phone\", \"company_name\"]"))
    source = models.ForeignKey(LeadSource, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("source"))
    team = models.ForeignKey(SalesTeam, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("team"))
    campaign_ref = models.CharField(_("campaign"), max_length=120, blank=True)
    thanks_message = models.CharField(_("thank-you message"), max_length=255, blank=True)
    allowed_origins = models.JSONField(_("allowed websites"), default=list, blank=True,
                                       help_text=_("Empty = any website"))
    ask_consent = models.BooleanField(_("ask marketing consent"), default=True)
    submissions = models.PositiveIntegerField(_("submissions"), default=0, editable=False)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="crm_form_code")]


class FormSubmission(VModel):
    form = models.ForeignKey(CaptureForm, on_delete=models.PROTECT, related_name="+", verbose_name=_("form"))
    data = models.JSONField(_("data"), default=dict)
    origin = models.CharField(_("website"), max_length=200, blank=True)
    ip_address = models.GenericIPAddressField(_("IP address"), null=True, blank=True)
    lead = models.ForeignKey(Lead, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                             verbose_name=_("lead"))
    rejected = models.CharField(_("rejected because"), max_length=120, blank=True)

    class Meta:
        ordering = ["-created_at"]
