"""Associations (module 146): every kind of association — professional, men's, women's, youth, neighbourhood
(CDQ), home-town (ressortissants), international, alumni, NGO. Legal status (Cameroon law 90/053), sections in a
hierarchy, members, dues, general assemblies with quorum and votes, elections and mandates, solidarity fund,
activities and projects, section cash book and remittance to the parent section, legal filings.
People and companies are Contacts (module 9); a tontine (module tontines) can be linked, never duplicated."""

from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, currency, money, unique_code

ZERO = Decimal("0")


# ── Reference lists ──────────────────────────────────────────────────────────────────────────
class AssociationType(VReference):
    """Kind of association: says which member fields are required (profession, area, origin, country)."""

    needs_profession = models.BooleanField(_("profession and order number required"), default=False)
    needs_area = models.BooleanField(_("neighbourhood, block and street required"), default=False)
    needs_origin = models.BooleanField(_("village of origin required"), default=False)
    needs_country = models.BooleanField(_("country of residence required"), default=False)
    companies_allowed = models.BooleanField(_("companies can be members"), default=False)
    is_party = models.BooleanField(_("political party (investitures, elected officials)"), default=False)

    class Meta(VReference.Meta):
        constraints = [unique_code("assoc_type")]


class MemberCategory(VReference):
    """Founder, active, honorary, benefactor, associate… : voting right and dues."""

    votes = models.BooleanField(_("voting right"), default=True)
    pays_dues = models.BooleanField(_("pays dues"), default=True)
    eligible = models.BooleanField(_("can be elected"), default=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("assoc_member_category")]


class Office(VReference):
    """Office in an organ: president, secretary general, treasurer, auditor…"""

    unique_holder = models.BooleanField(_("one holder at a time"), default=True)
    term_months = models.PositiveIntegerField(_("term (months)"), default=24)

    class Meta(VReference.Meta):
        constraints = [unique_code("assoc_office")]


class AidKind(VReference):
    """Solidarity case: bereavement, illness, birth, marriage… with its scale."""

    amount = money("standard amount")
    max_per_year = models.PositiveIntegerField(_("times per member and year"), default=1)

    class Meta(VReference.Meta):
        constraints = [unique_code("assoc_aid_kind")]


# ── Association, statutes, sections, organs ──────────────────────────────────────────────────
class Association(VModel):
    class LegalForm(models.TextChoices):
        DECLARED = "declared", _("Declared association")
        AUTHORISED = "authorised", _("Authorised (foreign or religious)")
        PUBLIC_UTILITY = "public_utility", _("Recognised of public utility")
        NGO = "ngo", _("NGO (approved)")
        UNION = "union", _("Trade union / professional order")
        PARTY = "party", _("Political party (law 90/056)")
        DE_FACTO = "de_facto", _("De facto (not declared)")

    class Status(models.TextChoices):
        DRAFT = "draft", _("Being set up")
        ACTIVE = "active", _("Active")
        SUSPENDED = "suspended", _("Suspended")
        DISSOLVED = "dissolved", _("Dissolved")

    FINAL = ("dissolved",)
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=200)
    acronym = models.CharField(_("acronym"), max_length=30, blank=True)
    type = models.ForeignKey(AssociationType, on_delete=models.PROTECT, related_name="+")
    legal_form = models.CharField(_("legal form"), max_length=16, choices=LegalForm.choices, default=LegalForm.DECLARED)
    purpose = models.TextField(_("purpose"), blank=True)
    founded_on = models.DateField(_("founded on"), null=True, blank=True)
    declared_on = models.DateField(_("declared on"), null=True, blank=True)
    receipt_number = models.CharField(_("declaration receipt number"), max_length=80, blank=True)
    authority = models.CharField(_("authority (prefecture, ministry)"), max_length=150, blank=True)
    headquarters = models.CharField(_("head office"), max_length=255, blank=True)
    contact = models.ForeignKey(
        "omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("association as a contact"),
    )
    currency = currency()
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)
    # Add-ons switched on for this association (addons.py); null: never configured, every add-on of the entity.
    enabled_addons = models.JSONField(_("enabled add-ons"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["name"]
        constraints = [unique_code("assoc_association")]

    def __str__(self) -> str:
        return self.acronym or self.name


class Statute(VModel):
    """Statutes or internal rules, in versions: one version in force per kind."""

    class Kind(models.TextChoices):
        STATUTES = "statutes", _("Statutes")
        RULES = "rules", _("Internal rules")
        CHARTER = "charter", _("Charter / code of ethics")

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        IN_FORCE = "in_force", _("In force")
        SUPERSEDED = "superseded", _("Superseded")

    FINAL = ("superseded",)
    association = models.ForeignKey(Association, on_delete=models.CASCADE, related_name="statutes")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.STATUTES)
    version = models.CharField(_("version"), max_length=20)
    adopted_on = models.DateField(_("adopted on"), null=True, blank=True, editable=False)
    meeting = models.ForeignKey(
        "Meeting", null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("adopted by")
    )
    text = models.TextField(_("text"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT, editable=False)

    class Meta:
        ordering = ["association", "kind", "-id"]


class Section(VModel):
    """Branch of the association: international → national → regional → local (any depth)."""

    class Level(models.TextChoices):
        INTERNATIONAL = "international", _("International")
        NATIONAL = "national", _("National")
        REGIONAL = "regional", _("Regional")
        LOCAL = "local", _("Local")
        BASE = "base", _("Base committee / cell")
        DIASPORA = "diaspora", _("Diaspora")

    association = models.ForeignKey(Association, on_delete=models.CASCADE, related_name="sections")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    level = models.CharField(_("level"), max_length=14, choices=Level.choices, default=Level.LOCAL)
    country = models.CharField(_("country"), max_length=2, blank=True)
    city = models.CharField(_("city"), max_length=100, blank=True)
    currency = currency()
    remittance_rate = models.DecimalField(
        _("share of dues remitted to the parent (%)"), max_digits=5, decimal_places=2, default=Decimal("0")
    )
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["association", "code"]
        constraints = [models.UniqueConstraint(fields=["association", "code"], name="assoc_section_code")]

    def __str__(self) -> str:
        return self.name


class Organ(VModel):
    class Kind(models.TextChoices):
        ASSEMBLY = "assembly", _("General assembly")
        BOARD = "board", _("Executive board")
        COUNCIL = "council", _("Council / board of directors")
        COMMITTEE = "committee", _("Committee / commission")
        AUDIT = "audit", _("Auditors")

    association = models.ForeignKey(Association, on_delete=models.CASCADE, related_name="organs")
    section = models.ForeignKey(Section, null=True, blank=True, on_delete=models.PROTECT, related_name="organs")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices)
    name = models.CharField(_("name"), max_length=150)
    quorum_percent = models.DecimalField(
        _("quorum (%) — empty = module setting"), max_digits=5, decimal_places=2, null=True, blank=True
    )

    class Meta:
        ordering = ["association", "kind", "name"]

    def __str__(self) -> str:
        return self.name


# ── Members ──────────────────────────────────────────────────────────────────────────────────
class Member(VModel):
    class Status(models.TextChoices):
        APPLICANT = "applicant", _("Applicant")
        ACTIVE = "active", _("Active")
        SUSPENDED = "suspended", _("Suspended")
        REJECTED = "rejected", _("Application rejected")
        RESIGNED = "resigned", _("Resigned")
        EXCLUDED = "excluded", _("Excluded")
        DECEASED = "deceased", _("Deceased")

    FINAL = ("rejected", "resigned", "excluded", "deceased")
    number = models.CharField(_("member number"), max_length=40, blank=True, editable=False)
    association = models.ForeignKey(Association, on_delete=models.PROTECT, related_name="members")
    section = models.ForeignKey(Section, null=True, blank=True, on_delete=models.PROTECT, related_name="members")
    contact = models.ForeignKey(
        "omni_contacts.Contact", on_delete=models.PROTECT, related_name="+", verbose_name=_("person or company")
    )
    category = models.ForeignKey(MemberCategory, on_delete=models.PROTECT, related_name="+")
    sponsor = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("sponsor")
    )
    applied_on = models.DateField(_("applied on"))
    admitted_on = models.DateField(_("admitted on"), null=True, blank=True, editable=False)
    card_valid_until = models.DateField(_("card valid until"), null=True, blank=True, editable=False)
    # per kind of association
    profession = models.CharField(_("profession"), max_length=120, blank=True)
    order_number = models.CharField(_("order / licence number"), max_length=60, blank=True)
    specialty = models.CharField(_("specialty"), max_length=120, blank=True)
    employer = models.CharField(_("employer / firm"), max_length=150, blank=True)
    area = models.CharField(_("neighbourhood"), max_length=120, blank=True)
    block = models.CharField(_("block"), max_length=60, blank=True)
    street = models.CharField(_("street / landmark"), max_length=150, blank=True)
    origin_village = models.CharField(_("village of origin"), max_length=120, blank=True)
    origin_division = models.CharField(_("division of origin"), max_length=120, blank=True)
    country = models.CharField(_("country of residence"), max_length=2, blank=True)
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.APPLICANT, editable=False
    )
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["association", "number"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""), name="assoc_member_number"),
            models.UniqueConstraint(
                fields=["association", "contact"],
                condition=~Q(status__in=["rejected", "resigned", "excluded", "deceased"]),
                name="assoc_member_once",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.contact}"


class MemberTransfer(VModel):
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="transfers")
    from_section = models.ForeignKey(Section, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    to_section = models.ForeignKey(Section, on_delete=models.PROTECT, related_name="+")
    date = models.DateField(_("date"))
    reason = models.CharField(_("reason"), max_length=255, blank=True)

    class Meta:
        ordering = ["-date"]


# ── Dues ─────────────────────────────────────────────────────────────────────────────────────
class DuesScale(VModel):
    class Period(models.TextChoices):
        ENTRY = "entry", _("Entry fee (once)")
        MONTHLY = "monthly", _("Monthly")
        QUARTERLY = "quarterly", _("Quarterly")
        YEARLY = "yearly", _("Yearly")

    association = models.ForeignKey(Association, on_delete=models.CASCADE, related_name="scales")
    category = models.ForeignKey(MemberCategory, on_delete=models.PROTECT, related_name="+")
    section = models.ForeignKey(
        Section, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("section (empty = all)"),
    )
    period = models.CharField(_("period"), max_length=10, choices=Period.choices, default=Period.YEARLY)
    amount = money("amount")
    currency = currency()
    valid_from = models.DateField(_("valid from"))

    class Meta:
        ordering = ["association", "category", "-valid_from"]
        constraints = [models.CheckConstraint(condition=Q(amount__gte=0), name="assoc_scale_positive")]


class DuesCall(VModel):
    """Call for dues of a period: one line per member who owes it."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        ISSUED = "issued", _("Issued")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    association = models.ForeignKey(Association, on_delete=models.PROTECT, related_name="calls")
    section = models.ForeignKey(Section, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    period = models.CharField(_("period"), max_length=10, choices=DuesScale.Period.choices)
    label = models.CharField(_("label"), max_length=120)
    period_start = models.DateField(_("period start"))
    due_date = models.DateField(_("due date"))
    expected = money("expected", editable=False)
    collected = money("collected", editable=False)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.DRAFT, editable=False)

    class Meta:
        ordering = ["-due_date"]

    def __str__(self) -> str:
        return self.label


class DuesLine(VModel):
    class Status(models.TextChoices):
        OPEN = "open", _("Due")
        PAID = "paid", _("Paid")
        WAIVED = "waived", _("Waived")

    call = models.ForeignKey(DuesCall, on_delete=models.CASCADE, related_name="lines")
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="dues")
    amount = money("amount")
    paid = money("paid", editable=False)
    due_date = models.DateField(_("due date"))
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.OPEN, editable=False)

    class Meta:
        ordering = ["due_date", "id"]
        constraints = [models.UniqueConstraint(fields=["call", "member"], name="assoc_dues_line_once")]

    @property
    def balance(self) -> Decimal:
        return self.amount - self.paid


class Payment(VModel):
    class Kind(models.TextChoices):
        DUES = "dues", _("Dues")
        ENTRY = "entry", _("Entry fee")
        SOLIDARITY = "solidarity", _("Solidarity contribution")
        DONATION = "donation", _("Donation")
        OTHER = "other", _("Other")

    class Method(models.TextChoices):
        CASH = "cash", _("Cash")
        MOBILE = "mobile", _("Mobile money")
        BANK = "bank", _("Bank transfer / cheque")

    class Status(models.TextChoices):
        RECORDED = "recorded", _("Recorded")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("cancelled",)
    number = models.CharField(_("receipt number"), max_length=40, blank=True, editable=False)
    member = models.ForeignKey(Member, null=True, blank=True, on_delete=models.PROTECT, related_name="payments")
    payer = models.CharField(_("payer (non-member)"), max_length=150, blank=True)
    line = models.ForeignKey(
        DuesLine, null=True, blank=True, on_delete=models.PROTECT, related_name="payments",
        verbose_name=_("dues line paid"),
    )
    association = models.ForeignKey(Association, on_delete=models.PROTECT, related_name="payments")
    section = models.ForeignKey(Section, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.DUES)
    date = models.DateField(_("date"))
    amount = money("amount")
    currency = currency()
    method = models.CharField(_("method"), max_length=8, choices=Method.choices, default=Method.CASH)
    reference = models.CharField(_("reference"), max_length=80, blank=True)
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.RECORDED, editable=False
    )
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["-date", "-id"]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="assoc_payment_positive")]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        from .services import after_payment  # RG08 dues line and call kept in step

        after_payment(self)


# ── Governance ───────────────────────────────────────────────────────────────────────────────
class Meeting(VModel):
    class Kind(models.TextChoices):
        ORDINARY = "ordinary", _("Ordinary")
        EXTRAORDINARY = "extraordinary", _("Extraordinary")

    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        CONVENED = "convened", _("Convened")
        HELD = "held", _("In session")
        CLOSED = "closed", _("Closed")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("closed", "cancelled")
    association = models.ForeignKey(Association, on_delete=models.PROTECT, related_name="meetings")
    organ = models.ForeignKey(Organ, on_delete=models.PROTECT, related_name="meetings")
    kind = models.CharField(_("kind"), max_length=14, choices=Kind.choices, default=Kind.ORDINARY)
    title = models.CharField(_("title"), max_length=200)
    starts_at = models.DateTimeField(_("date and time"))
    place = models.CharField(_("place"), max_length=200, blank=True)
    agenda = models.TextField(_("agenda"))
    second_call = models.BooleanField(_("second call (no quorum)"), default=False)
    convened_on = models.DateField(_("convened on"), null=True, blank=True, editable=False)
    voters = models.PositiveIntegerField(_("members with voting right"), default=0, editable=False)
    represented = models.PositiveIntegerField(_("present or represented"), default=0, editable=False)
    quorum_met = models.BooleanField(_("quorum met"), default=False, editable=False)
    minutes = models.TextField(_("minutes"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PLANNED, editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["-starts_at"]

    def __str__(self) -> str:
        return self.title


class MeetingAttendance(VModel):
    meeting = models.ForeignKey(Meeting, on_delete=models.CASCADE, related_name="attendances")
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="+")
    proxy = models.ForeignKey(
        Member, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("represented by (proxy)"),
    )

    class Meta:
        constraints = [models.UniqueConstraint(fields=["meeting", "member"], name="assoc_attendance_once")]


class Resolution(VModel):
    class Majority(models.TextChoices):
        SIMPLE = "simple", _("Simple majority")
        TWO_THIRDS = "two_thirds", _("Two-thirds majority")
        UNANIMITY = "unanimity", _("Unanimity")

    meeting = models.ForeignKey(Meeting, on_delete=models.CASCADE, related_name="resolutions")
    order = models.PositiveIntegerField(_("number"), default=1)
    title = models.CharField(_("title"), max_length=200)
    text = models.TextField(_("text"), blank=True)
    majority = models.CharField(_("majority"), max_length=10, choices=Majority.choices, default=Majority.SIMPLE)
    votes_for = models.PositiveIntegerField(_("for"), default=0)
    votes_against = models.PositiveIntegerField(_("against"), default=0)
    abstentions = models.PositiveIntegerField(_("abstentions"), default=0)
    adopted = models.BooleanField(_("adopted"), default=False, editable=False)

    class Meta:
        ordering = ["meeting", "order"]


class Election(VModel):
    class Status(models.TextChoices):
        OPEN = "open", _("Candidacies open")
        VOTING = "voting", _("Voting")
        PROCLAIMED = "proclaimed", _("Results proclaimed")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("proclaimed", "cancelled")
    association = models.ForeignKey(Association, on_delete=models.PROTECT, related_name="elections")
    organ = models.ForeignKey(Organ, on_delete=models.PROTECT, related_name="elections")
    meeting = models.ForeignKey(Meeting, null=True, blank=True, on_delete=models.PROTECT, related_name="elections")
    title = models.CharField(_("title"), max_length=200)
    date = models.DateField(_("date"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["-date"]

    def __str__(self) -> str:
        return self.title


class Candidacy(VModel):
    election = models.ForeignKey(Election, on_delete=models.CASCADE, related_name="candidacies")
    office = models.ForeignKey(Office, on_delete=models.PROTECT, related_name="+")
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="+")
    votes = models.PositiveIntegerField(_("votes"), default=0)
    elected = models.BooleanField(_("elected"), default=False, editable=False)

    class Meta:
        ordering = ["election", "office", "-votes"]
        constraints = [models.UniqueConstraint(fields=["election", "office", "member"], name="assoc_candidacy_once")]


class Mandate(VModel):
    organ = models.ForeignKey(Organ, on_delete=models.PROTECT, related_name="mandates")
    office = models.ForeignKey(Office, on_delete=models.PROTECT, related_name="+")
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="mandates")
    start = models.DateField(_("from"))
    end = models.DateField(_("until"), null=True, blank=True)
    election = models.ForeignKey(Election, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    ended_on = models.DateField(_("ended on"), null=True, blank=True)

    class Meta:
        ordering = ["organ", "office", "-start"]


# ── Solidarity, activities, finances, compliance ─────────────────────────────────────────────
class SolidarityRequest(VModel):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", _("Submitted")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")
        PAID = "paid", _("Paid")

    FINAL = ("rejected", "paid")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="aids")
    kind = models.ForeignKey(AidKind, on_delete=models.PROTECT, related_name="+")
    event_date = models.DateField(_("date of the event"))
    beneficiary = models.CharField(_("beneficiary / deceased"), max_length=150, blank=True)
    description = models.TextField(_("description"), blank=True)
    amount_granted = money("amount granted", editable=False)
    paid_on = models.DateField(_("paid on"), null=True, blank=True, editable=False)
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.SUBMITTED, editable=False
    )
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["-event_date"]


class Activity(VModel):
    class Kind(models.TextChoices):
        ACTIVITY = "activity", _("Activity")
        PROJECT = "project", _("Community project")
        EVENT = "event", _("Event")
        TRAINING = "training", _("Training")

    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        RUNNING = "running", _("Running")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("done", "cancelled")
    association = models.ForeignKey(Association, on_delete=models.PROTECT, related_name="activities")
    section = models.ForeignKey(Section, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.ACTIVITY)
    title = models.CharField(_("title"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    place = models.CharField(_("place"), max_length=200, blank=True)
    start = models.DateField(_("start"))
    end = models.DateField(_("end"), null=True, blank=True)
    budget = money("budget")
    spent = money("spent", editable=False)
    participants = models.PositiveIntegerField(_("participants"), default=0)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PLANNED, editable=False)

    class Meta:
        ordering = ["-start"]

    def __str__(self) -> str:
        return self.title


class CashEntry(VModel):
    """Cash book of a section: receipts (dues are added automatically) and expenses."""

    class Kind(models.TextChoices):
        INCOME = "income", _("Receipt")
        EXPENSE = "expense", _("Expense")

    association = models.ForeignKey(Association, on_delete=models.PROTECT, related_name="cash")
    section = models.ForeignKey(Section, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    date = models.DateField(_("date"))
    kind = models.CharField(_("kind"), max_length=8, choices=Kind.choices)
    category = models.CharField(_("category"), max_length=80)
    label = models.CharField(_("label"), max_length=200)
    amount = money("amount")
    currency = currency()
    activity = models.ForeignKey(Activity, null=True, blank=True, on_delete=models.PROTECT, related_name="entries")
    payment = models.OneToOneField(Payment, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                   editable=False)

    class Meta:
        ordering = ["-date", "-id"]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="assoc_cash_positive")]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        from .services import refresh_activity  # RG14 spent of the activity kept in step

        refresh_activity(self.activity_id)


class Remittance(VModel):
    """Share of the dues a section owes its parent section (quote-part)."""

    class Status(models.TextChoices):
        DUE = "due", _("Due")
        PAID = "paid", _("Paid")

    FINAL = ("paid",)
    section = models.ForeignKey(Section, on_delete=models.PROTECT, related_name="remittances")
    parent = models.ForeignKey(Section, on_delete=models.PROTECT, related_name="+")
    period_start = models.DateField(_("from"))
    period_end = models.DateField(_("until"))
    base = money("dues collected", editable=False)
    rate = models.DecimalField(_("rate (%)"), max_digits=5, decimal_places=2, editable=False, default=Decimal("0"))
    amount = money("amount due", editable=False)
    paid_on = models.DateField(_("paid on"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=6, choices=Status.choices, default=Status.DUE, editable=False)

    class Meta:
        ordering = ["-period_end"]


class LegalFiling(VModel):
    class Kind(models.TextChoices):
        DECLARATION = "declaration", _("Declaration")
        CHANGE = "change", _("Declaration of changes (board, statutes, seat)")
        ANNUAL_REPORT = "annual_report", _("Annual activity and financial report")
        APPROVAL = "approval", _("Approval / renewal")
        OTHER = "other", _("Other")

    class Status(models.TextChoices):
        TODO = "todo", _("To file")
        FILED = "filed", _("Filed")
        ACCEPTED = "accepted", _("Accepted")

    FINAL = ("accepted",)
    association = models.ForeignKey(Association, on_delete=models.CASCADE, related_name="filings")
    kind = models.CharField(_("kind"), max_length=14, choices=Kind.choices)
    authority = models.CharField(_("authority"), max_length=150)
    due_on = models.DateField(_("due on"), null=True, blank=True)
    filed_on = models.DateField(_("filed on"), null=True, blank=True, editable=False)
    reference = models.CharField(_("reference / receipt"), max_length=80, blank=True)
    notes = models.TextField(_("notes"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.TODO, editable=False)

    class Meta:
        ordering = ["due_on"]


class TontineLink(VModel):
    """A tontine of the tontines module run by the association or one of its sections (no duplication)."""

    association = models.ForeignKey(Association, on_delete=models.CASCADE, related_name="tontines")
    section = models.ForeignKey(Section, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    tontine_ref = models.CharField(_("tontine (id in the tontines module)"), max_length=40)
    label = models.CharField(_("label"), max_length=150)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["association", "tontine_ref"], name="assoc_tontine_once")]


# ── Political parties ────────────────────────────────────────────────────────────────────────
class Investiture(VModel):
    """Party nomination of a member for a public election (primary, then investiture)."""

    class Ballot(models.TextChoices):
        MUNICIPAL = "municipal", _("Municipal")
        LEGISLATIVE = "legislative", _("Legislative")
        REGIONAL = "regional", _("Regional")
        SENATORIAL = "senatorial", _("Senatorial")
        PRESIDENTIAL = "presidential", _("Presidential")

    class Status(models.TextChoices):
        PROPOSED = "proposed", _("Proposed")
        INVESTED = "invested", _("Invested")
        REJECTED = "rejected", _("Not retained")
        WITHDRAWN = "withdrawn", _("Withdrawn")

    FINAL = ("rejected", "withdrawn")
    association = models.ForeignKey(Association, on_delete=models.PROTECT, related_name="investitures")
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="investitures")
    ballot = models.CharField(_("election"), max_length=12, choices=Ballot.choices)
    year = models.PositiveIntegerField(_("year"))
    constituency = models.CharField(_("constituency / council"), max_length=150)
    list_position = models.PositiveIntegerField(_("position on the list"), null=True, blank=True)
    running_mate = models.BooleanField(_("substitute"), default=False)
    primary_votes = models.PositiveIntegerField(_("votes at the primary"), default=0)
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.PROPOSED, editable=False
    )
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["-year", "ballot", "constituency", "list_position"]


class ElectedOfficial(VModel):
    """Public office held by a member (mayor, councillor, MP, senator…) after a won election."""

    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="public_offices")
    investiture = models.ForeignKey(Investiture, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    office = models.CharField(_("office"), max_length=120)
    body = models.CharField(_("council / assembly"), max_length=150)
    start = models.DateField(_("from"))
    end = models.DateField(_("until"), null=True, blank=True)

    class Meta:
        ordering = ["-start"]
