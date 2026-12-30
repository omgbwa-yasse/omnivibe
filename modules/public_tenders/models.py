"""Data model of module 148 Public tenders (docs/06-classes.md): the company answers calls for tenders. Watch, decision,
response file and vault, pricing and guarantees, submission and result, then the contract until final acceptance.

The files (proof of deposit, reports, certificates) are the attachments of the records (omni/collab.py)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money, unique_code

USER = settings.AUTH_USER_MODEL
CONTACT = "omni_contacts.Contact"


class Category(models.TextChoices):
    WORKS = "works", _("Works")
    SUPPLIES = "supplies", _("Supplies")
    SERVICES = "services", _("Services")
    INTELLECTUAL = "intellectual", _("Consultancy services")


def rate(verbose: str, **kw) -> models.DecimalField:
    kw.setdefault("default", Decimal("0"))
    return models.DecimalField(_(verbose), max_digits=6, decimal_places=3, **kw)


# ── SD01 Referentials ──────────────────────────────────────────────────────────────────────────
class RuleSet(VReference):
    """Deadlines and rates of a country or of a funder (RG10, RG12, RG14), to be checked by the company."""
    country = models.CharField(_("country"), max_length=2, blank=True)
    source = models.TextField(_("legal source"), blank=True)
    checked = models.BooleanField(_("checked by the company"), default=False)
    bid_bond_extra_days = models.PositiveSmallIntegerField(_("bid bond: days beyond the validity of the bids"),
                                                           default=30)
    performance_min = rate("performance bond: minimum (%)")
    performance_max = rate("performance bond: maximum (%)", default=Decimal("100"))
    performance_days = models.PositiveSmallIntegerField(_("performance bond: days to provide it"), default=20)
    retention_max = rate("retention: maximum (%)", default=Decimal("10"))
    advance_max = rate("advance: maximum for works and services (%)", default=Decimal("20"))
    advance_max_supplies = rate("advance: maximum for supplies (%)", default=Decimal("40"))
    advance_from = rate("advance: recovered from (% done)", default=Decimal("40"))
    advance_to = rate("advance: fully recovered at (% done)", default=Decimal("80"))
    penalty_rate = rate("late penalty per day (per thousand)", default=Decimal("0.5"))
    penalty_days = models.PositiveSmallIntegerField(_("days at the first penalty rate"), default=30)
    penalty_rate_after = rate("late penalty per day afterwards (per thousand)", default=Decimal("1"))
    penalty_max = rate("penalties: maximum (%)", default=Decimal("10"))
    appeal_before_opening = models.PositiveSmallIntegerField(_("appeal on the file: working days before the opening"),
                                                             default=14)
    appeal_opening = models.PositiveSmallIntegerField(_("appeal on the opening: working days"), default=3)
    appeal_technical = models.PositiveSmallIntegerField(_("appeal on the technical review: working days"), default=3)
    appeal_result = models.PositiveSmallIntegerField(_("appeal on the result: working days"), default=5)

    class Meta(VReference.Meta):
        verbose_name = _("rules of a country")
        verbose_name_plural = _("rules of the countries")
        constraints = [unique_code("pt_ruleset")]


class PublicHoliday(VModel):
    """Days that are not working days (RG12)."""
    name = models.CharField(_("name"), max_length=120)
    date = models.DateField(_("date"))
    yearly = models.BooleanField(_("same date every year"), default=False)

    class Meta:
        verbose_name = _("public holiday")
        verbose_name_plural = _("public holidays")
        ordering = ["date"]

    def __str__(self) -> str:
        return self.name


class Section(models.TextChoices):
    ADMIN = "admin", _("Administrative documents")
    TECHNICAL = "technical", _("Technical bid")
    FINANCIAL = "financial", _("Financial bid")


class PieceType(VReference):
    """A document usually asked for; every new response file starts from this list (RG05)."""
    section = models.CharField(_("envelope"), max_length=10, choices=Section.choices, default=Section.ADMIN)
    category = models.CharField(_("only for"), max_length=12, choices=Category.choices, blank=True)
    mandatory = models.BooleanField(_("mandatory"), default=True)
    validity_months = models.PositiveSmallIntegerField(_("validity (months)"), null=True, blank=True)
    days_before = models.PositiveSmallIntegerField(_("ready N days before the deadline"), default=3)
    description = models.TextField(_("description"), blank=True)

    class Meta(VReference.Meta):
        verbose_name = _("type of document")
        verbose_name_plural = _("types of documents")
        constraints = [unique_code("pt_piecetype")]


class Criterion(VReference):
    """Question of the go / no-go grid, scored from 0 to 5 (RG04)."""
    weight = models.PositiveSmallIntegerField(_("weight"), default=1)
    eliminatory = models.BooleanField(_("eliminatory at 0"), default=False)
    description = models.TextField(_("description"), blank=True)

    class Meta(VReference.Meta):
        verbose_name = _("decision criterion")
        verbose_name_plural = _("decision criteria")
        constraints = [unique_code("pt_criterion")]


class LossReason(VReference):
    class Meta(VReference.Meta):
        verbose_name = _("reason of a loss")
        verbose_name_plural = _("reasons of the losses")
        constraints = [unique_code("pt_lossreason")]


# ── SD02 Watch ─────────────────────────────────────────────────────────────────────────────────
class Buyer(VModel):
    class Kind(models.TextChoices):
        STATE = "state", _("State administration")
        LOCAL = "local", _("Local authority")
        PUBLIC = "public", _("Public company or agency")
        FUNDER = "funder", _("International funder or project")
        PRIVATE = "private", _("Private company")

    name = models.CharField(_("name"), max_length=190)
    kind = models.CharField(_("type"), max_length=8, choices=Kind.choices, default=Kind.STATE)
    contact = models.ForeignKey(CONTACT, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("contact"))
    region = models.CharField(_("region"), max_length=120, blank=True)
    website = models.URLField(_("website"), blank=True)
    notes = models.TextField(_("notes"), blank=True)

    class Meta:
        verbose_name = _("buyer")
        verbose_name_plural = _("buyers")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Watch(VModel):
    """Alert of a person: the new notices that contain its words are reported to them (RG02)."""
    name = models.CharField(_("name"), max_length=120)
    user = models.ForeignKey(USER, null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                             verbose_name=_("person"))
    keywords = models.CharField(_("words (one is enough)"), max_length=500, blank=True,
                                help_text=_("Separated by commas."))
    excluded = models.CharField(_("excluded words"), max_length=300, blank=True, help_text=_("Separated by commas."))
    category = models.CharField(_("category"), max_length=12, choices=Category.choices, blank=True)
    region = models.CharField(_("region"), max_length=120, blank=True)
    min_amount = money("minimum amount")
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("alert")
        verbose_name_plural = _("alerts")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Notice(VModel):
    class Procedure(models.TextChoices):
        OPEN = "open", _("Open call for tenders")
        RESTRICTED = "restricted", _("Restricted call for tenders")
        INTERNATIONAL = "international", _("International call for tenders")
        TWO_STAGE = "two_stage", _("Two-stage call for tenders")
        QUOTATION = "quotation", _("Request for quotations")
        INTEREST = "interest", _("Call for expressions of interest")
        DIRECT = "direct", _("Direct agreement")

    class Status(models.TextChoices):
        NEW = "new", _("New notice")
        FOLLOWED = "followed", _("Followed")
        ANSWERED = "answered", _("Response in progress")
        IGNORED = "ignored", _("Set aside")
        CANCELLED = "cancelled", _("Cancelled by the buyer")

    FINAL = ("cancelled",)
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    reference = models.CharField(_("reference of the buyer"), max_length=190)
    title = models.CharField(_("subject"), max_length=300)
    buyer = models.ForeignKey(Buyer, on_delete=models.PROTECT, related_name="notices", verbose_name=_("buyer"))
    procedure = models.CharField(_("procedure"), max_length=14, choices=Procedure.choices, default=Procedure.OPEN)
    category = models.CharField(_("category"), max_length=12, choices=Category.choices, default=Category.SUPPLIES)
    region = models.CharField(_("region"), max_length=120, blank=True)
    funding = models.CharField(_("funding"), max_length=190, blank=True)
    published_on = models.DateField(_("published on"), null=True, blank=True)
    deadline = models.DateTimeField(_("deadline for the bids"))
    opening_at = models.DateTimeField(_("opening of the bids"), null=True, blank=True)
    place = models.CharField(_("place of deposit"), max_length=250, blank=True)
    online = models.BooleanField(_("online deposit"), default=False)
    url = models.URLField(_("web page"), blank=True, max_length=500)
    amount = money("estimated amount")
    bid_bond = money("bid bond required")
    file_price = money("price of the file")
    validity_days = models.PositiveSmallIntegerField(_("validity of the bids (days)"), default=90)
    summary = models.TextField(_("summary"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.NEW, editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)

    class Meta:
        verbose_name = _("notice")
        verbose_name_plural = _("notices")
        ordering = ["deadline"]
        constraints = [models.UniqueConstraint(fields=["entity", "buyer", "reference"], name="pt_notice_once")]
        indexes = [models.Index(fields=["entity", "status", "deadline"])]

    def __str__(self) -> str:
        return f"{self.reference} {self.title}"[:190]


class Lot(VModel):
    notice = models.ForeignKey(Notice, on_delete=models.CASCADE, related_name="lots", verbose_name=_("notice"))
    code = models.CharField(_("lot"), max_length=20)
    title = models.CharField(_("subject"), max_length=300)
    amount = money("estimated amount")
    bid_bond = money("bid bond required")

    class Meta:
        verbose_name = _("lot")
        verbose_name_plural = _("lots")
        ordering = ["notice", "code"]
        constraints = [models.UniqueConstraint(fields=["notice", "code"], name="pt_lot_once")]

    def __str__(self) -> str:
        return f"{self.code} · {self.title}"[:190]


# ── SD03 Decision, SD04 Response file ──────────────────────────────────────────────────────────
class Bid(VModel):
    class Status(models.TextChoices):
        STUDY = "study", _("Under study")
        DECISION = "decision", _("Decision awaited")
        PREPARING = "preparing", _("In preparation")
        READY = "ready", _("Ready to submit")
        SUBMITTED = "submitted", _("Submitted")
        WON = "won", _("Won")
        LOST = "lost", _("Lost")
        DECLINED = "declined", _("Not answered")
        CANCELLED = "cancelled", _("Cancelled by the buyer")

    FINAL = ("declined", "cancelled")                     # a won or lost response still receives its lessons
    OPEN = ("study", "decision", "preparing", "ready")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    notice = models.ForeignKey(Notice, on_delete=models.PROTECT, related_name="bids", verbose_name=_("notice"))
    title = models.CharField(_("title"), max_length=300, blank=True)
    manager = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("person in charge"))
    rules = models.ForeignKey(RuleSet, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                              verbose_name=_("applicable rules"))
    all_lots = models.BooleanField(_("answers every lot"), default=True)
    score = models.DecimalField(_("score (out of 100)"), max_digits=5, decimal_places=1, null=True, blank=True,
                                editable=False)
    asked_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                 editable=False, verbose_name=_("decision asked by"))
    decided_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                   editable=False, verbose_name=_("decided by"))
    decided_at = models.DateTimeField(_("decided at"), null=True, blank=True, editable=False)
    overhead_rate = rate("overheads (%)")
    discount_rate = rate("discount (%)")
    tax_rate = rate("tax rate (%)")
    total_cost = money("total cost", editable=False)
    total = money("total excluding tax", editable=False)
    total_incl = money("total including tax", editable=False)
    margin_rate = models.DecimalField(_("margin (%)"), max_digits=7, decimal_places=2, default=0, editable=False)
    margin_reason = models.CharField(_("why the margin is accepted"), max_length=500, blank=True, editable=False)
    strategy = models.TextField(_("strategy and points to watch"), blank=True)
    submitted_at = models.DateTimeField(_("submitted at"), null=True, blank=True, editable=False)
    receipt = models.CharField(_("receipt number"), max_length=120, blank=True, editable=False)
    opened_on = models.DateField(_("bids opened on"), null=True, blank=True)
    result_on = models.DateField(_("result published on"), null=True, blank=True)
    loss_reason = models.ForeignKey(LossReason, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                    editable=False, verbose_name=_("reason of the loss"))
    lessons = models.TextField(_("lessons learned"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.STUDY,
                              editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)

    class Meta:
        verbose_name = _("response")
        verbose_name_plural = _("responses")
        ordering = ["-id"]
        indexes = [models.Index(fields=["entity", "status"])]

    def __str__(self) -> str:
        return f"{self.number} {self.title}".strip()[:190]


class BidLot(VModel):
    """Lot answered, when the response does not cover them all."""
    bid = models.ForeignKey(Bid, on_delete=models.CASCADE, related_name="lots", verbose_name=_("response"))
    lot = models.ForeignKey(Lot, on_delete=models.PROTECT, related_name="+", verbose_name=_("lot"))

    class Meta:
        verbose_name = _("lot answered")
        verbose_name_plural = _("lots answered")
        constraints = [models.UniqueConstraint(fields=["bid", "lot"], name="pt_bidlot_once")]

    def __str__(self) -> str:
        return str(self.lot)


class Assessment(VModel):
    bid = models.ForeignKey(Bid, on_delete=models.CASCADE, related_name="assessments", verbose_name=_("response"))
    criterion = models.ForeignKey(Criterion, on_delete=models.PROTECT, related_name="+", verbose_name=_("criterion"))
    score = models.PositiveSmallIntegerField(_("score (0 to 5)"), null=True, blank=True)
    comment = models.CharField(_("comment"), max_length=500, blank=True)

    class Meta:
        verbose_name = _("assessment")
        verbose_name_plural = _("go / no-go grid")
        ordering = ["bid", "criterion__order"]
        constraints = [models.UniqueConstraint(fields=["bid", "criterion"], name="pt_assessment_once")]

    def __str__(self) -> str:
        return f"{self.criterion} : {self.score if self.score is not None else '?'}"


class VaultDocument(VModel):
    """Document of the company used again from one response to the next (RG06)."""
    class Kind(models.TextChoices):
        CERTIFICATE = "certificate", _("Certificate")
        LEGAL = "legal", _("Legal document")
        FINANCIAL = "financial", _("Financial statement")
        REFERENCE = "reference", _("Proof of a reference")
        CV = "cv", _("CV or diploma")
        EQUIPMENT = "equipment", _("Equipment")
        METHOD = "method", _("Method or technical sheet")

    title = models.CharField(_("title"), max_length=190)
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices, default=Kind.CERTIFICATE)
    type = models.ForeignKey(PieceType, null=True, blank=True, on_delete=models.PROTECT, related_name="vault",
                             verbose_name=_("type of document"))
    issuer = models.CharField(_("issued by"), max_length=190, blank=True)
    reference = models.CharField(_("reference"), max_length=120, blank=True)
    issued_on = models.DateField(_("issued on"), null=True, blank=True)
    expires_on = models.DateField(_("valid until"), null=True, blank=True)
    owner = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                              verbose_name=_("renewed by"))
    notes = models.TextField(_("notes"), blank=True)
    alerted_on = models.DateField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("document of the vault")
        verbose_name_plural = _("vault")
        ordering = ["expires_on", "title"]

    def __str__(self) -> str:
        return self.title

    def valid_on(self, day: dt.date) -> bool:
        return self.archived_at is None and (self.expires_on is None or self.expires_on >= day)


class PastProject(VModel):
    """Similar work already carried out, shown in the technical bids."""
    title = models.CharField(_("subject"), max_length=300)
    client = models.CharField(_("client"), max_length=190)
    category = models.CharField(_("category"), max_length=12, choices=Category.choices, default=Category.SUPPLIES)
    amount = money("amount")
    started_on = models.DateField(_("start"), null=True, blank=True)
    ended_on = models.DateField(_("end"), null=True, blank=True)
    role = models.CharField(_("role"), max_length=120, blank=True)
    proof = models.ForeignKey(VaultDocument, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                              verbose_name=_("proof"))
    description = models.TextField(_("description"), blank=True)

    class Meta:
        verbose_name = _("reference")
        verbose_name_plural = _("references")
        ordering = ["-ended_on"]

    def __str__(self) -> str:
        return self.title[:190]


class KeyPerson(VModel):
    """Person put forward in the technical bids."""
    name = models.CharField(_("name"), max_length=190)
    job = models.CharField(_("position"), max_length=190)
    diploma = models.CharField(_("diploma"), max_length=190, blank=True)
    years = models.PositiveSmallIntegerField(_("years of experience"), default=0)
    cv = models.ForeignKey(VaultDocument, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                           verbose_name=_("CV"))
    consent_on = models.DateField(_("agreement of the person on"), null=True, blank=True)

    class Meta:
        verbose_name = _("key person")
        verbose_name_plural = _("key staff")
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name}, {self.job}"[:190]


class Piece(VModel):
    class Status(models.TextChoices):
        TODO = "todo", _("To do")
        READY = "ready", _("Ready")
        APPROVED = "approved", _("Checked")
        SKIPPED = "skipped", _("Not required")

    bid = models.ForeignKey(Bid, on_delete=models.CASCADE, related_name="pieces", verbose_name=_("response"))
    type = models.ForeignKey(PieceType, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("type of document"))
    section = models.CharField(_("envelope"), max_length=10, choices=Section.choices, default=Section.ADMIN)
    order = models.PositiveSmallIntegerField(_("order"), default=0)
    title = models.CharField(_("title"), max_length=190)
    mandatory = models.BooleanField(_("mandatory"), default=True)
    assignee = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                 verbose_name=_("person in charge"))
    due_on = models.DateField(_("due on"), null=True, blank=True)
    vault = models.ForeignKey(VaultDocument, null=True, blank=True, on_delete=models.PROTECT, related_name="uses",
                              verbose_name=_("document of the vault"))
    notes = models.TextField(_("notes"), blank=True)
    prepared_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                    editable=False, verbose_name=_("prepared by"))
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.TODO, editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)
    alerted_on = models.DateField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("document of the file")
        verbose_name_plural = _("documents of the file")
        ordering = ["bid", "section", "order", "id"]

    def __str__(self) -> str:
        return self.title


class Question(VModel):
    """Clarification asked to the buyer before the deadline."""
    bid = models.ForeignKey(Bid, on_delete=models.CASCADE, related_name="questions", verbose_name=_("response"))
    title = models.CharField(_("question"), max_length=500)
    asked_on = models.DateField(_("sent on"), null=True, blank=True)
    answer = models.TextField(_("answer"), blank=True)
    answered_on = models.DateField(_("answered on"), null=True, blank=True)

    class Meta:
        verbose_name = _("question to the buyer")
        verbose_name_plural = _("questions to the buyer")
        ordering = ["bid", "id"]

    def __str__(self) -> str:
        return self.title[:190]


# ── SD05 Pricing, partners, guarantees ─────────────────────────────────────────────────────────
class PriceLine(VModel):
    bid = models.ForeignKey(Bid, on_delete=models.CASCADE, related_name="prices", verbose_name=_("response"))
    lot = models.ForeignKey(Lot, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                            verbose_name=_("lot"))
    code = models.CharField(_("item no."), max_length=30, blank=True)
    order = models.PositiveIntegerField(_("order"), default=0)
    label = models.CharField(_("description"), max_length=300)
    unit = models.CharField(_("unit"), max_length=20, blank=True)
    quantity = models.DecimalField(_("quantity"), max_digits=14, decimal_places=3, default=1)
    unit_cost = money("unit cost")
    unit_price = money("unit price")
    total_cost = money("total cost", editable=False)
    total = money("total", editable=False)

    class Meta:
        verbose_name = _("price line")
        verbose_name_plural = _("price schedule")
        ordering = ["bid", "order", "id"]

    def __str__(self) -> str:
        return f"{self.code} {self.label}".strip()[:190]


class Partner(VModel):
    class Role(models.TextChoices):
        LEADER = "leader", _("Leader")
        MEMBER = "member", _("Member of the group")
        SUBCONTRACTOR = "subcontractor", _("Subcontractor")

    bid = models.ForeignKey(Bid, on_delete=models.CASCADE, related_name="partners", verbose_name=_("response"))
    contact = models.ForeignKey(CONTACT, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("company"), help_text=_("Empty for our own company."))
    role = models.CharField(_("role"), max_length=13, choices=Role.choices, default=Role.MEMBER)
    joint = models.BooleanField(_("jointly and severally liable"), default=True)
    share = models.DecimalField(_("share (%)"), max_digits=5, decimal_places=2, default=0)
    tasks = models.CharField(_("services provided"), max_length=500, blank=True)
    agreement_on = models.DateField(_("group agreement signed on"), null=True, blank=True)

    class Meta:
        verbose_name = _("partner")
        verbose_name_plural = _("group and subcontractors")
        ordering = ["bid", "role"]

    def __str__(self) -> str:
        return f"{self.contact or self.entity} ({self.get_role_display()})"[:190]


class Guarantee(VModel):
    class Kind(models.TextChoices):
        BID = "bid", _("Bid bond")
        PERFORMANCE = "performance", _("Performance bond")
        ADVANCE = "advance", _("Advance payment bond")
        RETENTION = "retention", _("Bond replacing the retention")

    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested from the bank")
        ISSUED = "issued", _("Issued")
        DELIVERED = "delivered", _("Handed to the buyer")
        RELEASED = "released", _("Released")
        CALLED = "called", _("Called by the buyer")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("released", "called", "cancelled")
    RUNNING = ("requested", "issued", "delivered")
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices, default=Kind.BID)
    bid = models.ForeignKey(Bid, null=True, blank=True, on_delete=models.PROTECT, related_name="guarantees",
                            verbose_name=_("response"))
    contract = models.ForeignKey("Contract", null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="guarantees", verbose_name=_("public contract"))
    bank = models.CharField(_("bank or insurer"), max_length=190)
    reference = models.CharField(_("reference"), max_length=120, blank=True)
    amount = money("amount")
    fees = money("fees")
    issued_on = models.DateField(_("issued on"), null=True, blank=True)
    expires_on = models.DateField(_("valid until"), null=True, blank=True)
    released_on = models.DateField(_("released on"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=9, choices=Status.choices, default=Status.REQUESTED,
                              editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)
    alerted_on = models.DateField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("guarantee")
        verbose_name_plural = _("guarantees")
        ordering = ["expires_on"]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} {self.reference}".strip()


# ── SD06 Result and appeals ────────────────────────────────────────────────────────────────────
class Competitor(VModel):
    """Bid read at the opening session."""
    bid = models.ForeignKey(Bid, on_delete=models.CASCADE, related_name="competitors", verbose_name=_("response"))
    name = models.CharField(_("bidder"), max_length=190)
    ours = models.BooleanField(_("our bid"), default=False)
    amount = money("amount read (including tax)")
    technical_score = models.DecimalField(_("technical score"), max_digits=6, decimal_places=2, null=True, blank=True)
    rank = models.PositiveSmallIntegerField(_("rank"), null=True, blank=True)
    winner = models.BooleanField(_("winner"), default=False)
    notes = models.CharField(_("remarks (rejection, reservations)"), max_length=500, blank=True)

    class Meta:
        verbose_name = _("bid read at the opening")
        verbose_name_plural = _("opening of the bids")
        ordering = ["bid", "rank", "amount"]

    def __str__(self) -> str:
        return self.name


class Appeal(VModel):
    class Stage(models.TextChoices):
        FILE = "file", _("Tender file, before the opening")
        OPENING = "opening", _("Opening of the bids")
        TECHNICAL = "technical", _("Technical review")
        RESULT = "result", _("Result")

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SENT = "sent", _("Sent")
        ACCEPTED = "accepted", _("Accepted")
        REJECTED = "rejected", _("Rejected")

    FINAL = ("accepted", "rejected")
    bid = models.ForeignKey(Bid, on_delete=models.CASCADE, related_name="appeals", verbose_name=_("response"))
    stage = models.CharField(_("stage"), max_length=10, choices=Stage.choices, default=Stage.RESULT)
    title = models.CharField(_("subject"), max_length=300)
    facts = models.TextField(_("facts and breach of the rules"), blank=True)
    addressee = models.CharField(_("addressed to"), max_length=250, blank=True)
    limit_on = models.DateField(_("last day to send it"), null=True, blank=True, editable=False)
    sent_on = models.DateField(_("sent on"), null=True, blank=True, editable=False)
    late = models.BooleanField(_("sent after the limit"), default=False, editable=False)
    decision = models.TextField(_("decision received"), blank=True)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)
    alerted_on = models.DateField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("appeal")
        verbose_name_plural = _("appeals")
        ordering = ["-id"]

    def __str__(self) -> str:
        return self.title[:190]


# ── SD07 Contract and execution ────────────────────────────────────────────────────────────────
class Contract(VModel):
    class Status(models.TextChoices):
        AWARDED = "awarded", _("Awarded")
        RUNNING = "running", _("In progress")
        SUSPENDED = "suspended", _("Suspended")
        PROVISIONAL = "provisional", _("Provisionally accepted")
        CLOSED = "closed", _("Finally accepted")
        TERMINATED = "terminated", _("Terminated")

    FINAL = ("closed", "terminated")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    reference = models.CharField(_("reference of the buyer"), max_length=190, blank=True)
    title = models.CharField(_("subject"), max_length=300)
    bid = models.ForeignKey(Bid, null=True, blank=True, on_delete=models.PROTECT, related_name="contracts",
                            verbose_name=_("response"))
    buyer = models.ForeignKey(Buyer, on_delete=models.PROTECT, related_name="contracts", verbose_name=_("buyer"))
    rules = models.ForeignKey(RuleSet, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                              verbose_name=_("applicable rules"))
    category = models.CharField(_("category"), max_length=12, choices=Category.choices, default=Category.SUPPLIES)
    manager = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("person in charge"))
    amount = money("initial amount including tax")
    signed_on = models.DateField(_("signed on"), null=True, blank=True)
    notified_on = models.DateField(_("notified on"), null=True, blank=True)
    duration_days = models.PositiveIntegerField(_("duration (days)"), default=0)
    warranty_months = models.PositiveSmallIntegerField(_("warranty (months)"), default=12)
    advance_rate = rate("advance (%)")
    retention_rate = rate("retention (%)")
    start_on = models.DateField(_("start order on"), null=True, blank=True, editable=False)
    end_on = models.DateField(_("contractual end"), null=True, blank=True, editable=False)
    current_amount = money("amount with amendments", editable=False)
    provisional_on = models.DateField(_("provisional acceptance on"), null=True, blank=True, editable=False)
    final_on = models.DateField(_("final acceptance on"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=11, choices=Status.choices, default=Status.AWARDED,
                              editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)
    alerted_on = models.DateField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("public contract")
        verbose_name_plural = _("public contracts")
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"{self.number} {self.title}".strip()[:190]

    @property
    def days_late(self) -> int:
        end = self.provisional_on or timezone.localdate()
        return max(0, (end - self.end_on).days) if self.end_on else 0


class Amendment(VModel):
    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name="amendments",
                                 verbose_name=_("public contract"))
    title = models.CharField(_("subject"), max_length=300)
    amount_change = money("change of the amount (including tax)")
    days_change = models.IntegerField(_("change of the duration (days)"), default=0)
    signed_on = models.DateField(_("signed on"), null=True, blank=True, help_text=_("Counts once it is signed."))

    class Meta:
        verbose_name = _("amendment")
        verbose_name_plural = _("amendments")
        ordering = ["contract", "id"]

    def __str__(self) -> str:
        return self.title[:190]


class ServiceOrder(VModel):
    class Kind(models.TextChoices):
        START = "start", _("Start")
        SUSPEND = "suspend", _("Suspension")
        RESUME = "resume", _("Resumption")
        OTHER = "other", _("Other instruction")

    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name="orders",
                                 verbose_name=_("public contract"))
    kind = models.CharField(_("kind"), max_length=8, choices=Kind.choices, default=Kind.START)
    reference = models.CharField(_("reference"), max_length=120, blank=True)
    effective_on = models.DateField(_("effective on"))
    description = models.TextField(_("description"), blank=True)

    class Meta:
        verbose_name = _("service order")
        verbose_name_plural = _("service orders")
        ordering = ["contract", "effective_on", "id"]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} {self.reference}".strip()


class Statement(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SENT = "sent", _("Sent to the buyer")
        APPROVED = "approved", _("Approved")
        PAID = "paid", _("Paid")
        REJECTED = "rejected", _("Rejected")

    FINAL = ("paid", "rejected")
    contract = models.ForeignKey(Contract, on_delete=models.PROTECT, related_name="statements",
                                 verbose_name=_("public contract"))
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    is_advance = models.BooleanField(_("advance"), default=False)
    period_end = models.DateField(_("work done until"))
    gross = money("amount of the period including tax")
    retention = money("retention", editable=False)
    advance_recovered = money("advance recovered", editable=False)
    penalties = money("penalties")
    net = money("net to be paid", editable=False)
    sent_on = models.DateField(_("sent on"), null=True, blank=True, editable=False)
    approved_on = models.DateField(_("approved on"), null=True, blank=True, editable=False)
    paid_on = models.DateField(_("paid on"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)

    class Meta:
        verbose_name = _("statement of work")
        verbose_name_plural = _("statements of work")
        ordering = ["contract", "id"]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class Acceptance(VModel):
    class Kind(models.TextChoices):
        PROVISIONAL = "provisional", _("Provisional acceptance")
        FINAL = "final", _("Final acceptance")

    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name="acceptances",
                                 verbose_name=_("public contract"))
    kind = models.CharField(_("kind"), max_length=11, choices=Kind.choices, default=Kind.PROVISIONAL)
    held_on = models.DateField(_("held on"))
    pronounced = models.BooleanField(_("pronounced"), default=True)
    reserves = models.TextField(_("reservations"), blank=True)
    reserves_until = models.DateField(_("reservations to be lifted before"), null=True, blank=True)
    lifted_on = models.DateField(_("reservations lifted on"), null=True, blank=True)

    class Meta:
        verbose_name = _("acceptance")
        verbose_name_plural = _("acceptances")
        ordering = ["contract", "held_on"]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} {self.held_on}"
