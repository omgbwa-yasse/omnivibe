"""Microfinance (module 66), v0.2 — see docs/01b-referentiel.md for the sub-domains SD01–SD13.

Prudential rules (loan classes, provisions, TEG, usury, PAR) come from the compliance_finance pack,
customer due diligence and watchlists from the compliance_aml pack; postings go to accounting (25)."""
from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money, unique_code

RATE = dict(max_digits=6, decimal_places=3, default=Decimal("0"))
USER = settings.AUTH_USER_MODEL
FREQUENCY = [("weekly", _("Weekly")), ("biweekly", _("Every two weeks")), ("monthly", _("Monthly"))]


# ── SD01 Reference data ─────────────────────────────────────────────────────────────────────────
class Branch(VReference):
    """Branch or service point of the institution (agence)."""
    address = models.CharField(_("address"), max_length=255, blank=True)
    manager = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("branch manager"))
    opened_on = models.DateField(_("opened on"), null=True, blank=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("mf_branch")]


class EconomicSector(VReference):
    """Nomenclature of financed activities (regulatory breakdown of the portfolio)."""

    class Meta(VReference.Meta):
        constraints = [unique_code("mf_sector")]


class LoanPurpose(VReference):
    sector = models.ForeignKey(EconomicSector, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("economic sector"))

    class Meta(VReference.Meta):
        constraints = [unique_code("mf_purpose")]


class GuaranteeType(VReference):
    """T1 — kind of guarantee: behaviour (pledged savings, personal guarantor) and haircut."""
    behaviour = models.CharField(_("behaviour"), max_length=10, default="collateral",
                                 choices=[("guarantor", _("Personal guarantor")), ("collateral", _("Collateral")),
                                          ("savings", _("Pledged savings")), ("title", _("Land title")),
                                          ("deposit", _("Cash deposit"))])
    haircut = models.DecimalField(_("haircut %"), **RATE)
    requires_document = models.BooleanField(_("document deposited"), default=False)

    class Meta(VReference.Meta):
        constraints = [unique_code("mf_guaranteetype")]


class AccountingRule(VReference):
    """SD13 — operation → journal, debit and credit accounts (RCSFD / PCEMF chart, set by the client)."""
    OPERATIONS = [("deposit", _("Deposit")), ("withdrawal", _("Withdrawal")), ("savings_interest", _("Savings interest")),
                  ("savings_fee", _("Savings fee")), ("disbursement", _("Loan disbursement")),
                  ("loan_fee", _("Loan fees")), ("insurance", _("Credit insurance")),
                  ("repayment_principal", _("Principal repaid")), ("repayment_interest", _("Interest received")),
                  ("repayment_penalty", _("Penalties received")), ("share_subscription", _("Shares subscribed")),
                  ("share_refund", _("Shares refunded")), ("provision_charge", _("Provision charge")),
                  ("provision_reversal", _("Provision reversal")), ("write_off", _("Write-off")),
                  ("recovery", _("Recovery after write-off")), ("cash_transfer", _("Cash transfer"))]
    operation = models.CharField(_("operation"), max_length=22, choices=OPERATIONS)
    journal_code = models.CharField(_("journal"), max_length=10, default="MF")
    debit_account = models.CharField(_("debit account"), max_length=20, blank=True)
    credit_account = models.CharField(_("credit account"), max_length=20, blank=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("mf_accountingrule"),
                       models.UniqueConstraint(fields=["entity", "operation"], name="mf_accountingrule_operation")]


# ── SD02 Members ────────────────────────────────────────────────────────────────────────────────
class Member(VModel):
    """Member (sociétaire) or client of the institution; a group for solidarity lending."""

    class Status(models.TextChoices):
        CANDIDATE = "candidate", _("Candidate")
        ACTIVE = "active", _("Active")
        SUSPENDED = "suspended", _("Suspended")
        LEFT = "left", _("Left")

    FINAL = ("left",)
    number = models.CharField(_("member number"), max_length=30, blank=True, editable=False)
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    kind = models.CharField(_("kind"), max_length=10, default="individual",
                            choices=[("individual", _("Individual")), ("group", _("Solidarity group")),
                                     ("company", _("Company"))])
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.PROTECT, related_name="members")
    officer = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("loan officer"))
    joined_on = models.DateField(_("joined on"))
    gender = models.CharField(_("gender"), max_length=1, blank=True,
                              choices=[("f", _("Woman")), ("m", _("Man"))])
    birth_date = models.DateField(_("birth date"), null=True, blank=True)
    sector = models.ForeignKey(EconomicSector, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("economic sector"))
    occupation = models.CharField(_("activity"), max_length=150, blank=True)
    monthly_income = money("declared monthly income")
    is_insider = models.BooleanField(_("director, officer or staff"), default=False)
    share_capital = money("share capital paid", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.CANDIDATE,
                              editable=False)
    exit_kind = models.CharField(_("exit"), max_length=10, blank=True, editable=False,
                                 choices=[("resigned", _("Resigned")), ("deceased", _("Deceased")),
                                          ("excluded", _("Excluded"))])
    left_on = models.DateField(_("left on"), null=True, blank=True, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "contact"], name="mf_member_contact")]

    def __str__(self) -> str:
        return f"{self.number} {self.contact}"


class GroupMembership(VModel):
    group = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="group_members",
                              verbose_name=_("solidarity group"))
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="groups")
    role = models.CharField(_("role"), max_length=10, default="member",
                            choices=[("president", _("President")), ("treasurer", _("Treasurer")),
                                     ("secretary", _("Secretary")), ("member", _("Member"))])
    joined_on = models.DateField(_("joined on"))
    left_on = models.DateField(_("left on"), null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["group", "member"], condition=Q(left_on__isnull=True),
                                               name="mf_group_member_active")]


class Beneficiary(VModel):
    """Heir of the member's savings and shares (ayant droit)."""
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="beneficiaries")
    name = models.CharField(_("name"), max_length=150)
    relationship = models.CharField(_("relationship"), max_length=60)
    phone = models.CharField(_("phone"), max_length=30, blank=True)
    share = models.DecimalField(_("share %"), max_digits=5, decimal_places=2, default=Decimal("100"))


class ShareTransaction(VModel):
    """Movement of the member's share capital (parts sociales)."""
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="share_moves")
    date = models.DateField(_("date"))
    kind = models.CharField(_("kind"), max_length=12,
                            choices=[("subscription", _("Subscription")), ("refund", _("Refund"))])
    count = models.PositiveIntegerField(_("number of shares"))
    amount = money("amount")
    reference = models.CharField(_("reference"), max_length=60, blank=True)

    class Meta:
        ordering = ["date", "id"]


# ── SD04 Cash ───────────────────────────────────────────────────────────────────────────────────
class CashDesk(VReference):
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="desks")
    max_cash = money("cash limit")
    is_vault = models.BooleanField(_("vault"), default=False)

    class Meta(VReference.Meta):
        constraints = [unique_code("mf_cashdesk")]


class CashSession(VModel):
    """Teller day: opening cash, operations, counted cash, difference; validated by someone else."""

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        CLOSED = "closed", _("Closed")
        VALIDATED = "validated", _("Validated")

    FINAL = ("validated",)
    desk = models.ForeignKey(CashDesk, on_delete=models.PROTECT, related_name="sessions")
    teller = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+", verbose_name=_("teller"))
    date = models.DateField(_("date"))
    opening_cash = money("opening cash")
    cash_in = money("cash in", editable=False)
    cash_out = money("cash out", editable=False)
    counted_cash = money("counted cash", null=True, blank=True, editable=False)
    difference = money("difference", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)
    validated_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                     editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["desk"], condition=Q(status="open"),
                                               name="mf_one_open_session_per_desk")]

    @property
    def expected_cash(self) -> Decimal:
        return self.opening_cash + self.cash_in - self.cash_out

    def __str__(self) -> str:
        return f"{self.desk} {self.date}"


class CashTransfer(VModel):
    """Cash supply or removal between two desks (or the vault)."""

    class Status(models.TextChoices):
        SENT = "sent", _("Sent")
        RECEIVED = "received", _("Received")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("received", "cancelled")
    from_session = models.ForeignKey(CashSession, on_delete=models.PROTECT, related_name="transfers_out")
    to_desk = models.ForeignKey(CashDesk, on_delete=models.PROTECT, related_name="+")
    to_session = models.ForeignKey(CashSession, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="transfers_in", editable=False)
    amount = money("amount")
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.SENT,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)


# ── SD03 Savings ────────────────────────────────────────────────────────────────────────────────
class SavingsProduct(VReference):
    kind = models.CharField(_("kind"), max_length=6, default="demand",
                            choices=[("demand", _("Demand savings")), ("term", _("Term deposit"))])
    annual_rate = models.DecimalField(_("annual interest %"), **RATE)
    min_balance = money("minimum balance")
    term_months = models.PositiveSmallIntegerField(_("term (months)"), default=0)
    monthly_fee = money("monthly fee")
    withdrawal_fee = money("withdrawal fee")
    early_withdrawal_penalty = models.DecimalField(_("early withdrawal penalty % of interest"), **RATE)
    auto_renew = models.BooleanField(_("renewed at maturity"), default=False)

    class Meta(VReference.Meta):
        constraints = [unique_code("mf_savingsproduct")]


class SavingsAccount(VModel):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        DORMANT = "dormant", _("Dormant")
        BLOCKED = "blocked", _("Blocked")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    number = models.CharField(_("account number"), max_length=30, blank=True, editable=False)
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="savings")
    co_holder = models.ForeignKey(Member, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                  verbose_name=_("joint holder"))
    product = models.ForeignKey(SavingsProduct, on_delete=models.PROTECT, related_name="+")
    opened_on = models.DateField(_("opened on"))
    maturity = models.DateField(_("maturity"), null=True, blank=True, editable=False)
    balance = money("balance", editable=False)
    pledged = money("pledged as loan guarantee", editable=False)
    last_activity = models.DateField(_("last customer operation"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.ACTIVE,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(balance__gte=0), name="mf_savings_non_negative")]

    def __str__(self) -> str:
        return self.number


class SavingsTransaction(VModel):
    KINDS = [("deposit", _("Deposit")), ("withdrawal", _("Withdrawal")), ("interest", _("Interest")),
             ("fee", _("Fee")), ("repayment", _("Loan repayment")), ("disbursement", _("Loan disbursement")),
             ("reversal", _("Reversal"))]
    account = models.ForeignKey(SavingsAccount, on_delete=models.PROTECT, related_name="transactions")
    date = models.DateField(_("date"))
    kind = models.CharField(_("kind"), max_length=12, choices=KINDS)
    amount = models.DecimalField(_("amount (signed)"), max_digits=16, decimal_places=2)
    balance_after = money("balance after")
    reference = models.CharField(_("reference"), max_length=60, blank=True)
    session = models.ForeignKey(CashSession, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("cash session"))
    reversal_of = models.OneToOneField("self", null=True, blank=True, on_delete=models.PROTECT,
                                       related_name="reversed_by")

    class Meta:
        ordering = ["date", "id"]


class StandingOrder(VModel):
    """Automatic payment of the loan instalments from a savings account (RG32)."""

    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        SUSPENDED = "suspended", _("Suspended")
        ENDED = "ended", _("Ended")

    FINAL = ("ended",)
    account = models.ForeignKey(SavingsAccount, on_delete=models.PROTECT, related_name="standing_orders")
    loan = models.ForeignKey("Loan", on_delete=models.PROTECT, related_name="standing_orders")
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.ACTIVE,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)
    last_run = models.DateField(_("last run"), null=True, blank=True, editable=False)


# ── SD05–SD08 Credit ────────────────────────────────────────────────────────────────────────────
class LoanProduct(VReference):
    method = models.CharField(_("interest method"), max_length=9, default="declining",
                              choices=[("declining", _("Declining balance (constant instalment)")),
                                       ("flat", _("Flat rate"))])
    frequency = models.CharField(_("frequency"), max_length=8, choices=FREQUENCY, default="monthly")
    target = models.CharField(_("borrowers"), max_length=10, default="any",
                              choices=[("any", _("Any member")), ("individual", _("Individuals and companies")),
                                       ("group", _("Solidarity groups"))])
    annual_rate = models.DecimalField(_("annual interest %"), **RATE)
    fee_rate = models.DecimalField(_("application fee %"), **RATE)
    insurance_rate = models.DecimalField(_("credit insurance %"), **RATE)
    min_amount = money("minimum amount")
    max_amount = money("maximum amount")
    max_term_months = models.PositiveSmallIntegerField(_("maximum term (months)"), default=12)
    max_grace_periods = models.PositiveSmallIntegerField(_("maximum grace periods"), default=0)
    guarantee_ratio = models.DecimalField(_("guarantees required (% of the loan)"), **RATE)
    savings_ratio = models.DecimalField(_("compulsory savings (% of the loan)"), **RATE)
    late_daily_rate = models.DecimalField(_("late penalty per day %"), **RATE)

    class Meta(VReference.Meta):
        constraints = [unique_code("mf_loanproduct")]


class CommitteeSession(VModel):
    """Credit committee meeting; its decisions approve or reject the applications above the delegation."""

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    number = models.CharField(_("number"), max_length=30, blank=True, editable=False)
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    date = models.DateField(_("date"))
    attendees = models.TextField(_("members present"), blank=True)
    minutes = models.TextField(_("minutes"), blank=True)
    status = models.CharField(_("status"), max_length=6, choices=Status.choices, default=Status.OPEN,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    def __str__(self) -> str:
        return self.number or str(self.date)


class Loan(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Application")
        SUBMITTED = "submitted", _("Submitted")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")
        CANCELLED = "cancelled", _("Cancelled")
        DISBURSED = "disbursed", _("Disbursed")
        CLOSED = "closed", _("Repaid")
        WRITTEN_OFF = "written_off", _("Written off")

    FINAL = ("rejected", "cancelled", "closed", "written_off")
    number = models.CharField(_("number"), max_length=30, blank=True, editable=False)
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="loans")
    product = models.ForeignKey(LoanProduct, on_delete=models.PROTECT, related_name="+")
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.PROTECT, related_name="loans")
    officer = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("loan officer"))
    purpose_type = models.ForeignKey(LoanPurpose, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+", verbose_name=_("loan purpose"))
    amount = money("amount")
    term_months = models.PositiveSmallIntegerField(_("term (months)"))
    frequency = models.CharField(_("frequency"), max_length=8, choices=FREQUENCY, blank=True)
    grace_periods = models.PositiveSmallIntegerField(_("grace periods (interest only)"), default=0)
    annual_rate = models.DecimalField(_("annual interest %"), **RATE, editable=False)
    purpose = models.CharField(_("purpose"), max_length=255, blank=True)
    first_due = models.DateField(_("first instalment"), null=True, blank=True)
    fees = money("fees", editable=False)
    insurance = money("credit insurance", editable=False)
    effective_rate = models.DecimalField(_("effective annual rate (TEG) %"), max_digits=7, decimal_places=2,
                                         null=True, blank=True, editable=False)
    disbursed_on = models.DateField(null=True, blank=True, editable=False)
    disbursement_account = models.ForeignKey(SavingsAccount, null=True, blank=True, on_delete=models.PROTECT,
                                             related_name="+", editable=False)
    committee_decision = models.ForeignKey("CommitteeDecision", null=True, blank=True, on_delete=models.PROTECT,
                                           related_name="+", editable=False)
    approved_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                    editable=False)
    restructured_count = models.PositiveSmallIntegerField(_("restructurings"), default=0, editable=False)
    recovered = money("recovered after write-off", editable=False)
    pledges = models.JSONField(_("savings pledged"), default=list, blank=True, editable=False)
    officer_notes = models.TextField(_("credit committee notes"), blank=True)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="mf_loan_positive")]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class CreditAnalysis(VModel):
    """RG22 — repayment capacity from the field visit."""
    loan = models.OneToOneField(Loan, on_delete=models.CASCADE, related_name="analysis")
    visit_on = models.DateField(_("field visit"), null=True, blank=True)
    business_revenue = money("monthly business revenue")
    business_expenses = money("monthly business expenses")
    household_expenses = money("monthly household expenses")
    other_debts = money("other monthly debt payments")
    capacity = money("repayment capacity", editable=False)
    opinion = models.CharField(_("officer opinion"), max_length=10, default="favourable",
                               choices=[("favourable", _("Favourable")), ("reserved", _("With reservations")),
                                        ("negative", _("Negative"))])
    notes = models.TextField(_("notes"), blank=True)


class CommitteeDecision(VModel):
    session = models.ForeignKey(CommitteeSession, on_delete=models.PROTECT, related_name="decisions")
    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="decisions")
    decision = models.CharField(_("decision"), max_length=10,
                                choices=[("approved", _("Approved")), ("rejected", _("Rejected")),
                                         ("adjourned", _("Adjourned"))])
    approved_amount = money("amount granted", null=True, blank=True)
    approved_term = models.PositiveSmallIntegerField(_("term granted (months)"), null=True, blank=True)
    conditions = models.TextField(_("conditions"), blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["session", "loan"], name="mf_decision_once_per_session")]


class Installment(VModel):
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name="schedule")
    n = models.PositiveSmallIntegerField(_("no."))
    due_date = models.DateField(_("due date"))
    principal = money("principal")
    interest = money("interest")
    paid_principal = money("principal paid")
    paid_interest = money("interest paid")
    paid_penalty = money("penalties paid")
    paid_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["loan", "n"]
        constraints = [models.UniqueConstraint(fields=["loan", "n"], name="mf_installment_n")]

    @property
    def due(self) -> Decimal:
        return self.principal + self.interest - self.paid_principal - self.paid_interest


class Guarantee(VModel):
    class Status(models.TextChoices):
        HELD = "held", _("Held")
        RELEASED = "released", _("Released")
        REALIZED = "realized", _("Realized")

    FINAL = ("released", "realized")
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name="guarantees")
    type = models.ForeignKey(GuaranteeType, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("guarantee type"))
    kind = models.CharField(_("kind"), max_length=10, blank=True,
                            choices=[("guarantor", _("Personal guarantor")), ("collateral", _("Collateral")),
                                     ("savings", _("Pledged savings")), ("title", _("Land title")),
                                     ("deposit", _("Cash deposit"))])
    description = models.CharField(_("description"), max_length=255)
    value = money("value declared")
    retained_value = money("value retained", editable=False)
    document_ref = models.CharField(_("document reference"), max_length=100, blank=True)
    guarantor = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="+")
    savings_account = models.ForeignKey(SavingsAccount, null=True, blank=True, on_delete=models.PROTECT,
                                        related_name="+")
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.HELD,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)
    realized_amount = money("amount realized", editable=False)


class Repayment(VModel):
    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="repayments")
    date = models.DateField(_("date"))
    kind = models.CharField(_("kind"), max_length=10, default="normal",
                            choices=[("normal", _("Repayment")), ("recovery", _("Recovery after write-off")),
                                     ("guarantee", _("Guarantee realized")), ("reversal", _("Reversal"))])
    amount = money("amount")
    penalty = money("penalties", editable=False)
    interest = money("interest", editable=False)
    principal = money("principal", editable=False)
    channel = models.CharField(_("channel"), max_length=10, default="cash",
                               choices=[("cash", _("Cash")), ("savings", _("From savings")),
                                        ("mobile", _("Mobile money"))])
    session = models.ForeignKey(CashSession, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("cash session"))
    allocation = models.JSONField(_("allocation"), default=list, blank=True, editable=False)
    reversal_of = models.OneToOneField("self", null=True, blank=True, on_delete=models.PROTECT,
                                       related_name="reversed_by", editable=False)

    class Meta:
        ordering = ["date", "id"]


# ── SD09 Restructuring and recovery ─────────────────────────────────────────────────────────────
class Rescheduling(VModel):
    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="reschedulings")
    date = models.DateField(_("date"))
    reason = models.TextField(_("reason"))
    days_past_due = models.PositiveIntegerField(_("days past due"), default=0)
    outstanding_principal = money("principal outstanding")
    capitalized_interest = money("interest capitalized")
    new_term_months = models.PositiveSmallIntegerField(_("new term (months)"))
    first_due = models.DateField(_("first instalment"))


class RecoveryAction(VModel):
    KINDS = [("call", _("Phone call")), ("sms", _("Text message")), ("visit", _("Visit")),
             ("letter", _("Reminder letter")), ("formal_notice", _("Formal notice")),
             ("guarantor", _("Guarantor called on")), ("litigation", _("Litigation"))]
    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="recovery_actions")
    date = models.DateField(_("date"))
    kind = models.CharField(_("kind"), max_length=14, choices=KINDS)
    result = models.TextField(_("result"), blank=True)
    promise_on = models.DateField(_("payment promised on"), null=True, blank=True)
    promise_amount = money("amount promised")
    promise_kept = models.BooleanField(_("promise kept"), null=True, blank=True, editable=False)
    next_action_on = models.DateField(_("next action on"), null=True, blank=True)

    class Meta:
        ordering = ["-date", "-id"]


# ── SD10 Portfolio and provisions ───────────────────────────────────────────────────────────────
class ProvisionRun(VModel):
    """Monthly portfolio classification and provisions (arrêté)."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        VALIDATED = "validated", _("Validated")

    FINAL = ("validated",)
    date = models.DateField(_("closing date"))
    outstanding = money("outstanding", editable=False)
    at_risk = money("portfolio at risk", editable=False)
    provisions = money("provisions required", editable=False)
    previous = money("provisions of the previous run", editable=False)
    change = money("charge (+) or reversal (−)", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "date"], name="mf_provisionrun_date")]

    def __str__(self) -> str:
        return str(self.date)


class ProvisionLine(VModel):
    run = models.ForeignKey(ProvisionRun, on_delete=models.CASCADE, related_name="lines")
    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="+")
    days_past_due = models.PositiveIntegerField(_("days past due"))
    loan_class = models.CharField(_("class"), max_length=30)
    restructured = models.BooleanField(_("restructured"), default=False)
    outstanding = money("outstanding")
    rate = models.DecimalField(_("provision rate %"), max_digits=5, decimal_places=2)
    provision = money("provision")
