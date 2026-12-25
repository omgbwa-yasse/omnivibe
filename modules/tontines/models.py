"""Tontines (module 99) v0.2: rotating savings groups (ROSCA) — fixed order, draw or auction, several hands per
member, elected officers, sessions with attendance and quorum, contributions, typed penalties, debts carried by
the guarantor, payouts net of debts, hand transfers and rank swaps, cash box with loans and aid, closing of the
cycle and renewal. Sub-domains SD01–SD06 in docs/01b-referentiel.md."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money

USER = settings.AUTH_USER_MODEL


# ── SD01 Reference lists ────────────────────────────────────────────────────────────────────────
class PenaltyType(VReference):
    """Late, absence, misconduct, phone ringing… with its amount (règlement intérieur)."""
    amount = money("amount")
    automatic = models.CharField(_("applied automatically on"), max_length=8, blank=True,
                                 choices=[("", _("Never (manual)")), ("late", _("Late contribution")),
                                          ("absence", _("Absence"))])

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="uniq_tt_penaltytype_code")]


class AidType(VReference):
    """Bereavement, illness, birth, marriage… paid from the solidarity fund."""
    max_amount = money("maximum amount")
    requires_document = models.BooleanField(_("supporting document required"), default=True)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="uniq_tt_aidtype_code")]


# ── SD02 Constitution ───────────────────────────────────────────────────────────────────────────
class Tontine(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Being formed")
        RUNNING = "running", _("Running")
        SUSPENDED = "suspended", _("Suspended")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    code = models.CharField(_("code"), max_length=20)
    name = models.CharField(_("name"), max_length=150)
    cycle = models.PositiveSmallIntegerField(_("cycle no."), default=1)
    previous = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                 verbose_name=_("previous cycle"))
    share_amount = money("contribution per hand and session")
    frequency = models.CharField(_("frequency"), max_length=8, default="monthly",
                                 choices=[("weekly", _("Weekly")), ("biweekly", _("Every two weeks")),
                                          ("monthly", _("Monthly"))])
    allocation = models.CharField(_("beneficiary chosen by"), max_length=8, default="order",
                                  choices=[("order", _("Fixed order")), ("draw", _("Draw")),
                                           ("auction", _("Auction (highest bid)"))])
    max_hands_per_member = models.PositiveSmallIntegerField(_("maximum hands per member"), default=3)
    entry_fee = money("entry fee (to the cash box)")
    late_penalty = money("penalty for a late contribution")
    absence_penalty = money("penalty for an absence")
    solidarity_amount = money("solidarity fund contribution per hand and session")
    host_fee = money("fee kept by the house per session")
    guarantee_required = models.BooleanField(_("beneficiary must give a guarantor"), default=True)
    start_date = models.DateField(_("first session"))
    venue = models.CharField(_("usual venue"), max_length=150, blank=True)
    rules = models.TextField(_("internal rules"), blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code", "cycle"], name="tt_code_cycle")]

    def __str__(self) -> str:
        return f"{self.name} ({self.cycle})" if self.cycle > 1 else self.name


class TontineMember(VModel):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        EXCLUDED = "excluded", _("Excluded")
        LEFT = "left", _("Left")

    FINAL = ("excluded", "left")
    tontine = models.ForeignKey(Tontine, on_delete=models.CASCADE, related_name="members")
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    hands = models.PositiveSmallIntegerField(_("hands (shares)"), default=1)
    order = models.PositiveSmallIntegerField(_("order of payout"), null=True, blank=True)
    guarantor = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="+", verbose_name=_("guarantor"))
    heir = models.CharField(_("heir (in case of death)"), max_length=150, blank=True)
    joined_on = models.DateField(_("joined on"), null=True, blank=True)
    entry_fee_paid = models.BooleanField(_("entry fee paid"), default=False, editable=False)
    hands_received = models.PositiveSmallIntegerField(default=0, editable=False)
    is_active = models.BooleanField(default=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.ACTIVE,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tontine", "contact"], name="tt_member_unique")]

    def __str__(self) -> str:
        return str(self.contact)


class Officer(VModel):
    """Member of the bureau, elected for the cycle (RG21: one holder per role at a time)."""
    ROLES = [("president", _("President")), ("treasurer", _("Treasurer")), ("secretary", _("Secretary")),
             ("censor", _("Censor")), ("auditor", _("Auditor"))]
    tontine = models.ForeignKey(Tontine, on_delete=models.CASCADE, related_name="officers")
    member = models.ForeignKey(TontineMember, on_delete=models.PROTECT, related_name="offices")
    role = models.CharField(_("role"), max_length=10, choices=ROLES)
    since = models.DateField(_("since"))
    until = models.DateField(_("until"), null=True, blank=True)


# ── SD03 Sessions ───────────────────────────────────────────────────────────────────────────────
class Session(VModel):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        OPEN = "open", _("Open")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    tontine = models.ForeignKey(Tontine, on_delete=models.CASCADE, related_name="sessions")
    n = models.PositiveSmallIntegerField(_("no."))
    date = models.DateField(_("date"))
    host = models.ForeignKey(TontineMember, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("host"))
    venue = models.CharField(_("venue"), max_length=150, blank=True)
    beneficiary = models.ForeignKey(TontineMember, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+", editable=False)
    winning_bid = money("winning bid (auction)", editable=False)
    pot = money("amount due to the beneficiary", editable=False)
    collected = money("contributions collected", editable=False)
    penalties = money("penalties", editable=False)
    present = models.PositiveSmallIntegerField(_("present or represented"), default=0, editable=False)
    minutes = models.TextField(_("minutes"), blank=True)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.PLANNED, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["tontine", "n"]
        constraints = [models.UniqueConstraint(fields=["tontine", "n"], name="tt_session_n")]

    def __str__(self) -> str:
        return f"{self.tontine} — {self.n}"


class Attendance(VModel):
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="attendance")
    member = models.ForeignKey(TontineMember, on_delete=models.PROTECT, related_name="attendance")
    presence = models.CharField(_("presence"), max_length=12, default="present",
                                choices=[("present", _("Present")), ("represented", _("Represented")),
                                         ("excused", _("Excused")), ("absent", _("Absent"))])
    proxy = models.CharField(_("represented by"), max_length=150, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["session", "member"], name="tt_attendance_unique")]


class Contribution(VModel):
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="contributions")
    member = models.ForeignKey(TontineMember, on_delete=models.PROTECT, related_name="contributions")
    amount = money("amount")
    penalty = money("penalty")
    late = models.BooleanField(default=False)
    paid_on = models.DateField(_("paid on"))
    method = models.CharField(_("method"), max_length=8, default="cash",
                              choices=[("cash", _("Cash")), ("mobile", _("Mobile money")), ("bank", _("Bank"))])
    reference = models.CharField(_("reference"), max_length=60, blank=True)
    paid_by_guarantor = models.BooleanField(_("paid by the guarantor"), default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["session", "member"], name="tt_contribution_unique")]


class Penalty(VModel):
    """Fine of a member (RG15): paid into the cash box, or carried as a debt."""
    tontine = models.ForeignKey(Tontine, on_delete=models.CASCADE, related_name="penalty_list")
    session = models.ForeignKey(Session, null=True, blank=True, on_delete=models.PROTECT, related_name="fines")
    member = models.ForeignKey(TontineMember, on_delete=models.PROTECT, related_name="penalties")
    type = models.ForeignKey(PenaltyType, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    amount = money("amount")
    reason = models.CharField(_("reason"), max_length=200, blank=True)
    paid = models.BooleanField(_("paid"), default=False, editable=False)
    waived = models.BooleanField(_("waived"), default=False, editable=False)


class Debt(VModel):
    """What a member still owes: a missed contribution, an unpaid fine, a loan in default (RG19)."""
    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        SETTLED = "settled", _("Settled")
        GUARANTOR = "guarantor", _("Carried by the guarantor")
        WRITTEN_OFF = "written_off", _("Written off")

    FINAL = ("settled", "written_off")
    tontine = models.ForeignKey(Tontine, on_delete=models.CASCADE, related_name="debts")
    member = models.ForeignKey(TontineMember, on_delete=models.PROTECT, related_name="debts")
    session = models.ForeignKey(Session, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    kind = models.CharField(_("kind"), max_length=12,
                            choices=[("contribution", _("Missed contribution")), ("penalty", _("Unpaid fine")),
                                     ("loan", _("Loan in default"))])
    amount = money("amount owed")
    settled = money("settled", editable=False)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.OPEN,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    @property
    def rest(self):
        return self.amount - self.settled


# ── SD04 Beneficiary ────────────────────────────────────────────────────────────────────────────
class Bid(VModel):
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="bids")
    member = models.ForeignKey(TontineMember, on_delete=models.PROTECT, related_name="+")
    amount = money("bid (discount given up)")


class Payout(VModel):
    """Payment of the pot to the beneficiary (RG11): gross − bid − house fee − debts deducted = net."""
    class Status(models.TextChoices):
        DUE = "due", _("Due")
        PAID = "paid", _("Paid")

    FINAL = ("paid",)
    session = models.OneToOneField(Session, on_delete=models.PROTECT, related_name="payout")
    member = models.ForeignKey(TontineMember, on_delete=models.PROTECT, related_name="payouts")
    gross = money("contributions collected")
    bid = money("bid")
    fee = money("house fee")
    deductions = money("debts deducted")
    net = money("net paid")
    method = models.CharField(_("method"), max_length=8, default="cash",
                              choices=[("cash", _("Cash")), ("mobile", _("Mobile money")), ("bank", _("Bank"))])
    reference = models.CharField(_("reference"), max_length=60, blank=True)
    paid_on = models.DateField(_("paid on"), null=True, blank=True, editable=False)
    paid_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                editable=False)
    status = models.CharField(_("status"), max_length=6, choices=Status.choices, default=Status.DUE, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class HandTransfer(VModel):
    """A member hands over one of its hands not yet served to someone else (RG12)."""
    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        APPROVED = "approved", _("Approved")
        REFUSED = "refused", _("Refused")

    FINAL = ("approved", "refused")
    tontine = models.ForeignKey(Tontine, on_delete=models.CASCADE, related_name="hand_transfers")
    member = models.ForeignKey(TontineMember, on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("member giving up the hand"))
    to_contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                                   verbose_name=_("new holder"))
    price = money("price agreed between them")
    reason = models.CharField(_("reason"), max_length=200, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.REQUESTED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class RankSwap(VModel):
    """Two members not served yet swap their payout ranks, both agreeing (RG13)."""
    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        APPROVED = "approved", _("Approved")
        REFUSED = "refused", _("Refused")

    FINAL = ("approved", "refused")
    tontine = models.ForeignKey(Tontine, on_delete=models.CASCADE, related_name="swaps")
    first = models.ForeignKey(TontineMember, on_delete=models.PROTECT, related_name="+", verbose_name=_("member"))
    second = models.ForeignKey(TontineMember, on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("swaps with"))
    compensation = money("compensation paid by the first")
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.REQUESTED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)


# ── SD05 Cash box ───────────────────────────────────────────────────────────────────────────────
class FundMovement(VModel):
    """Caisse: entry fees, solidarity, fines, auction proceeds, house fees, loans and repayments, aid,
    closing distribution."""
    KINDS = [("entry", _("Entry fee")), ("solidarity", _("Solidarity contribution")), ("penalty", _("Penalty")),
             ("auction", _("Auction proceeds")), ("fee", _("House fee")), ("loan", _("Loan granted")),
             ("repayment", _("Loan repaid")), ("aid", _("Aid paid (bereavement, illness…)")),
             ("debt", _("Debt settled")), ("closing", _("Closing distribution")), ("other", _("Other"))]
    tontine = models.ForeignKey(Tontine, on_delete=models.CASCADE, related_name="fund")
    date = models.DateField(_("date"))
    kind = models.CharField(_("kind"), max_length=12, choices=KINDS)
    amount = money("amount (signed)")
    member = models.ForeignKey(TontineMember, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    session = models.ForeignKey(Session, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    label = models.CharField(_("label"), max_length=200, blank=True)


class Loan(VModel):
    """Loan from the cash box to a member (RG16, RG17)."""
    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        APPROVED = "approved", _("Approved")
        DISBURSED = "disbursed", _("Disbursed")
        REPAID = "repaid", _("Repaid")
        DEFAULTED = "defaulted", _("Defaulted")
        REFUSED = "refused", _("Refused")

    FINAL = ("repaid", "defaulted", "refused")
    tontine = models.ForeignKey(Tontine, on_delete=models.CASCADE, related_name="loans")
    member = models.ForeignKey(TontineMember, on_delete=models.PROTECT, related_name="loans")
    amount = money("amount")
    rate = models.DecimalField(_("interest % for the loan"), max_digits=5, decimal_places=2, default=0,
                               editable=False)
    interest = money("interest", editable=False)
    months = models.PositiveSmallIntegerField(_("duration (months)"), default=1)
    purpose = models.CharField(_("purpose"), max_length=200, blank=True)
    guarantor = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="+", verbose_name=_("guarantor"))
    disbursed_on = models.DateField(_("disbursed on"), null=True, blank=True, editable=False)
    due_on = models.DateField(_("due on"), null=True, blank=True, editable=False)
    repaid = money("repaid", editable=False)
    approved_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                    editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.REQUESTED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    @property
    def rest(self):
        return self.amount + self.interest - self.repaid


class LoanRepayment(VModel):
    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="repayments")
    date = models.DateField(_("date"))
    amount = money("amount")
    by_guarantor = models.BooleanField(_("paid by the guarantor"), default=False)


class AidRequest(VModel):
    """Aid from the solidarity fund (RG18)."""
    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        APPROVED = "approved", _("Approved")
        PAID = "paid", _("Paid")
        REFUSED = "refused", _("Refused")

    FINAL = ("paid", "refused")
    tontine = models.ForeignKey(Tontine, on_delete=models.CASCADE, related_name="aid_requests")
    member = models.ForeignKey(TontineMember, on_delete=models.PROTECT, related_name="aid_requests")
    type = models.ForeignKey(AidType, on_delete=models.PROTECT, related_name="+")
    amount = money("amount")
    event_date = models.DateField(_("date of the event"))
    details = models.CharField(_("details"), max_length=255, blank=True)
    document = models.CharField(_("supporting document"), max_length=150, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.REQUESTED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)


# ── SD06 Closing ────────────────────────────────────────────────────────────────────────────────
class ClosureLine(VModel):
    """Final settlement of a member at the closing of the cycle (RG20)."""
    tontine = models.ForeignKey(Tontine, on_delete=models.CASCADE, related_name="closure")
    member = models.ForeignKey(TontineMember, on_delete=models.PROTECT, related_name="+")
    contributed = money("contributed")
    received = money("received")
    fund_share = money("share of the cash box")
    debts = money("debts left")
    balance = money("to pay (+) or to collect (−)")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tontine", "member"], name="tt_closure_unique")]
