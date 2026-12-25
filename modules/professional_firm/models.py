"""Law or accounting firm (module 68) v0.2: practice areas, activity codes, rate cards, client identification
(AML: lawyers and accountants are designated professions), matters with parties, team, phases and recorded
conflict checks, engagement letters, documents, time entries, disbursements, client trust funds (CARPA-type),
recurring deadlines (procedural or tax), pre-bills with adjusted lines, bills through module 17 and their payments."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money, unique_code

USER = settings.AUTH_USER_MODEL


class PracticeArea(VReference):
    """Domaine d'activité: business law, litigation, tax, audit, payroll, bookkeeping…"""
    default_deadline_days = models.PositiveSmallIntegerField(_("default deadline reminder (days)"), default=7)

    class Meta(VReference.Meta):
        constraints = [unique_code("pf_area")]


class ActivityCode(VReference):
    """Nature of the work (drafting, hearing, advice, travel, bookkeeping…), billable by default or not."""
    billable = models.BooleanField(_("billable by default"), default=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("pf_activity")]


class ExpenseType(VReference):
    """Kind of disbursement (court fees, bailiff, stamps, travel…): a true disbursement carries no VAT."""
    taxable = models.BooleanField(_("subject to VAT"), default=False)

    class Meta(VReference.Meta):
        constraints = [unique_code("pf_expense")]


class Court(VReference):
    """Court or authority (tribunal, court of appeal, CCJA, tax office…)."""
    city = models.CharField(_("city"), max_length=80, blank=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("pf_court")]


class ClientCheck(VModel):
    """Identification of the client and of its beneficial owners before acting (CEMAC / UEMOA AML rules for
    lawyers and accountants), renewed periodically (RG12)."""
    class Status(models.TextChoices):
        PENDING = "pending", _("To approve")
        APPROVED = "approved", _("Approved")
        REFUSED = "refused", _("Refused")

    FINAL = ("refused",)
    client = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    checked_on = models.DateField(_("checked on"))
    id_document = models.CharField(_("identity document or company register no."), max_length=100)
    beneficial_owners = models.TextField(_("beneficial owners"), blank=True)
    funds_origin = models.CharField(_("origin of funds"), max_length=200, blank=True)
    pep = models.BooleanField(_("politically exposed person"), default=False)
    risk = models.CharField(_("risk"), max_length=8, default="standard",
                            choices=[("low", _("Low")), ("standard", _("Standard")), ("high", _("High"))])
    valid_until = models.DateField(_("valid until"), null=True, blank=True, editable=False)
    approved_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                    editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PENDING,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Rate(VModel):
    """Hourly rate by professional (or grade) and optionally by practice area."""
    user = models.ForeignKey(USER, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    grade = models.CharField(_("grade"), max_length=40, blank=True,
                             help_text=_("Partner, senior, associate, trainee… when no person is given"))
    area = models.ForeignKey(PracticeArea, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    hourly = money("hourly rate")
    valid_from = models.DateField(_("valid from"))


class Matter(VModel):
    class Status(models.TextChoices):
        INTAKE = "intake", _("Intake (conflict check)")
        OPEN = "open", _("Open")
        SUSPENDED = "suspended", _("Suspended")
        CLOSED = "closed", _("Closed")
        ARCHIVED = "archived", _("Archived")

    FINAL = ("archived",)
    number = models.CharField(_("matter number"), max_length=40, blank=True, editable=False)
    client = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    title = models.CharField(_("title"), max_length=200)
    area = models.ForeignKey(PracticeArea, on_delete=models.PROTECT, related_name="+")
    responsible = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+", verbose_name=_("partner"))
    opposing = models.ManyToManyField("omni_contacts.Contact", blank=True, related_name="+",
                                      verbose_name=_("opposing / adverse parties"))
    fee_mode = models.CharField(_("fee arrangement"), max_length=12, default="hourly",
                                choices=[("hourly", _("Time spent")), ("fixed", _("Fixed fee")),
                                         ("contingency", _("Success fee")), ("subscription", _("Monthly retainer"))])
    fixed_fee = money("fixed fee / monthly retainer")
    success_rate = models.DecimalField(_("success fee %"), max_digits=5, decimal_places=2, default=0)
    budget = money("estimated budget")
    court = models.CharField(_("court / authority"), max_length=150, blank=True)
    court_ref = models.ForeignKey(Court, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                  verbose_name=_("court"))
    case_reference = models.CharField(_("docket / case number"), max_length=80, blank=True)
    engagement_signed_on = models.DateField(_("engagement letter signed on"), null=True, blank=True)
    project_ref = models.CharField(_("project (module 13)"), max_length=40, blank=True)
    conflict_checked_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT,
                                            related_name="+", editable=False)
    conflict_hits = models.JSONField(default=list, blank=True, editable=False)
    opened_on = models.DateField(null=True, blank=True, editable=False)
    closed_on = models.DateField(null=True, blank=True, editable=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.INTAKE, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class MatterParty(VModel):
    """Party to a matter with its role; adverse roles feed the conflict check (RG14)."""
    ROLES = [("co_client", _("Co-client")), ("adverse", _("Adverse party")), ("adverse_counsel", _("Adverse counsel")),
             ("related", _("Related company or person")), ("witness", _("Witness")), ("expert", _("Court expert")),
             ("other", _("Other"))]
    matter = models.ForeignKey(Matter, on_delete=models.CASCADE, related_name="parties")
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    role = models.CharField(_("role"), max_length=16, choices=ROLES)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["matter", "contact", "role"], name="pf_party_unique")]


class MatterTeam(VModel):
    """Professional working on a matter (RG11: only the team records time when P11)."""
    matter = models.ForeignKey(Matter, on_delete=models.CASCADE, related_name="team")
    user = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    role = models.CharField(_("role"), max_length=10, default="associate",
                            choices=[("partner", _("Partner")), ("associate", _("Associate")),
                                     ("trainee", _("Trainee")), ("assistant", _("Assistant"))])

    class Meta:
        constraints = [models.UniqueConstraint(fields=["matter", "user"], name="pf_team_unique")]


class ConflictCheck(VModel):
    """Record of each conflict search, its hits and the waiver if any (RG01, RG14)."""
    matter = models.ForeignKey(Matter, on_delete=models.CASCADE, related_name="conflict_checks")
    hits = models.JSONField(default=list, blank=True)
    waived_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    waiver_reason = models.TextField(_("waiver reason"), blank=True)


class EngagementLetter(VModel):
    """Lettre de mission / convention d'honoraires: scope and fee terms signed by the client (RG13)."""
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SENT = "sent", _("Sent")
        SIGNED = "signed", _("Signed")
        TERMINATED = "terminated", _("Terminated")

    FINAL = ("terminated",)
    matter = models.ForeignKey(Matter, on_delete=models.CASCADE, related_name="letters")
    version = models.PositiveSmallIntegerField(_("version"), default=1)
    scope = models.TextField(_("scope of the engagement"))
    fee_terms = models.TextField(_("fee terms"), blank=True)
    fee_mode = models.CharField(_("fee arrangement"), max_length=12, default="hourly",
                                choices=[("hourly", _("Time spent")), ("fixed", _("Fixed fee")),
                                         ("contingency", _("Success fee")), ("subscription", _("Monthly retainer"))])
    signed_on = models.DateField(_("signed on"), null=True, blank=True, editable=False)
    document = models.CharField(_("signed document reference"), max_length=150, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Phase(VModel):
    """Phase of a matter (or recurring mission period) with its budget (RG20)."""
    matter = models.ForeignKey(Matter, on_delete=models.CASCADE, related_name="phases")
    name = models.CharField(_("name"), max_length=150)
    order = models.PositiveSmallIntegerField(_("order"), default=0)
    budget = money("budget")
    done = models.BooleanField(_("done"), default=False)

    class Meta:
        ordering = ["matter", "order"]


class MatterDocument(VModel):
    """Document of the file: pleading, deed, opinion, return filed, correspondence."""
    matter = models.ForeignKey(Matter, on_delete=models.CASCADE, related_name="documents")
    title = models.CharField(_("title"), max_length=200)
    kind = models.CharField(_("kind"), max_length=12, default="other",
                            choices=[("pleading", _("Pleading")), ("deed", _("Deed")), ("opinion", _("Opinion")),
                                     ("filing", _("Filing")), ("letter", _("Correspondence")), ("other", _("Other"))])
    date = models.DateField(_("date"))
    reference = models.CharField(_("reference or location"), max_length=200, blank=True)
    confidential = models.BooleanField(_("restricted to the team"), default=False)


class TimeEntry(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        APPROVED = "approved", _("Approved")
        BILLED = "billed", _("Billed")
        WRITTEN_OFF = "written_off", _("Written off")

    FINAL = ("billed", "written_off")
    matter = models.ForeignKey(Matter, on_delete=models.PROTECT, related_name="time")
    user = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    date = models.DateField(_("date"))
    minutes = models.PositiveIntegerField(_("minutes"))
    billed_minutes = models.PositiveIntegerField(_("billable minutes"), default=0, editable=False)
    description = models.CharField(_("work done"), max_length=500)
    billable = models.BooleanField(_("billable"), default=True)
    activity = models.ForeignKey(ActivityCode, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                 verbose_name=_("activity"))
    phase = models.ForeignKey(Phase, null=True, blank=True, on_delete=models.PROTECT, related_name="time",
                              verbose_name=_("phase"))
    approved_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                    editable=False)
    billed_amount = money("amount billed", editable=False)
    rate = money("hourly rate applied", editable=False)
    amount = money("value", editable=False)
    bill = models.ForeignKey("Bill", null=True, blank=True, on_delete=models.SET_NULL, related_name="time",
                             editable=False)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(minutes__gt=0), name="pf_time_positive")]


class Disbursement(VModel):
    """Frais et débours: court fees, bailiff, stamps, travel — re-invoiced at cost (no VAT on true disbursements)."""
    matter = models.ForeignKey(Matter, on_delete=models.PROTECT, related_name="disbursements")
    date = models.DateField(_("date"))
    label = models.CharField(_("label"), max_length=200)
    amount = money("amount")
    taxable = models.BooleanField(_("subject to VAT (expense, not a true disbursement)"), default=False)
    type = models.ForeignKey(ExpenseType, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    receipt = models.CharField(_("receipt reference"), max_length=100, blank=True)
    bill = models.ForeignKey("Bill", null=True, blank=True, on_delete=models.SET_NULL, related_name="disbursements",
                             editable=False)


class TrustTransaction(VModel):
    """Client funds held in trust (provision): deposit, transfer to fees, refund, payment to a third party."""
    matter = models.ForeignKey(Matter, on_delete=models.PROTECT, related_name="trust")
    date = models.DateField(_("date"))
    kind = models.CharField(_("kind"), max_length=12,
                            choices=[("deposit", _("Deposit by the client")), ("fees", _("Applied to a bill")),
                                     ("payout", _("Paid to a third party")), ("refund", _("Refund to the client")),
                                     ("transfer_in", _("Transfer from another matter")),
                                     ("transfer_out", _("Transfer to another matter"))])
    amount = money("amount")
    reference = models.CharField(_("reference"), max_length=80, blank=True)
    balance_after = money("balance after", editable=False)


class Deadline(VModel):
    """Délai de procédure, échéance fiscale, audience…"""
    matter = models.ForeignKey(Matter, on_delete=models.CASCADE, related_name="deadlines")
    kind = models.CharField(_("kind"), max_length=12, default="procedural",
                            choices=[("hearing", _("Hearing")), ("procedural", _("Procedural deadline")),
                                     ("tax", _("Tax filing")), ("statutory", _("Statutory / corporate")),
                                     ("internal", _("Internal"))])
    title = models.CharField(_("title"), max_length=200)
    due = models.DateField(_("due"))
    owner = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    done_on = models.DateField(null=True, blank=True)
    remind_days = models.PositiveSmallIntegerField(_("remind (days before)"), default=7)
    recurrence = models.CharField(_("recurrence"), max_length=10, blank=True,
                                  choices=[("", _("None")), ("monthly", _("Monthly")), ("quarterly", _("Quarterly")),
                                           ("yearly", _("Yearly"))])
    outcome = models.TextField(_("outcome (hearing result, filing reference)"), blank=True)


class Bill(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft (pre-bill)")
        ISSUED = "issued", _("Issued")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("issued", "cancelled")
    number = models.CharField(max_length=40, blank=True, editable=False)
    matter = models.ForeignKey(Matter, on_delete=models.PROTECT, related_name="bills")
    period_end = models.DateField(_("work up to"))
    fees = money("fees", editable=False)
    disbursements_total = money("disbursements", editable=False)
    success_fee = money("success fee")
    discount = money("discount")
    trust_applied = money("paid from trust funds", editable=False)
    total = money("total invoiced", editable=False)
    paid = money("paid", editable=False)
    invoice_number = models.CharField(max_length=40, blank=True, editable=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class BillLine(VModel):
    """Line of a pre-bill: time entry, disbursement or fee, with the amount the partner decides to bill (RG16)."""
    bill = models.ForeignKey(Bill, on_delete=models.CASCADE, related_name="lines")
    kind = models.CharField(_("kind"), max_length=12,
                            choices=[("time", _("Time")), ("disbursement", _("Disbursement")), ("fee", _("Fee"))])
    time = models.ForeignKey(TimeEntry, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    disbursement = models.ForeignKey(Disbursement, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    description = models.CharField(_("description"), max_length=500)
    value = money("value", editable=False)
    amount = money("amount billed")
    adjustment_reason = models.CharField(_("reason of the adjustment"), max_length=200, blank=True)


class BillPayment(VModel):
    """Payment of a bill by the client (module 17) or from trust funds (RG17)."""
    bill = models.ForeignKey(Bill, on_delete=models.PROTECT, related_name="payments")
    date = models.DateField(_("date"))
    amount = money("amount")
    method = models.CharField(_("method"), max_length=20, default="transfer")
    reference = models.CharField(_("reference"), max_length=80, blank=True)
