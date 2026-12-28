"""Church (module 145): members and households, groups and ministries, sacraments and registers,
services and attendance, tithes, offerings and pledges, pastoral care and prayer requests.
People are Contacts (module 9); assets go to Fixed assets (module 23), events to Events."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, currency, money, unique_code


class GroupKind(VReference):
    class Meta(VReference.Meta):
        constraints = [unique_code("church_group_kind")]


class SacramentType(VReference):
    """Baptism, confirmation, marriage… : its own register (book) and certificate."""

    once = models.BooleanField(_("received only once"), default=True)
    prefix = models.CharField(_("register prefix"), max_length=10, blank=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("church_sacrament_type")]


class ServiceType(VReference):
    class Meta(VReference.Meta):
        constraints = [unique_code("church_service_type")]


class Fund(VReference):
    """Destination of the gifts: tithe, offering, building, mission… (accounting account optional)."""

    is_tithe = models.BooleanField(_("tithe"), default=False)
    account_code = models.CharField(_("accounting account"), max_length=20, blank=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("church_fund")]


class Household(VModel):
    name = models.CharField(_("name"), max_length=150)
    address = models.CharField(_("address"), max_length=255, blank=True)
    phone = models.CharField(_("phone"), max_length=40, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Member(VModel):
    class Status(models.TextChoices):
        VISITOR = "visitor", _("Visitor")
        REGULAR = "regular", _("Regular attender")
        MEMBER = "member", _("Member")
        INACTIVE = "inactive", _("Inactive")
        TRANSFERRED = "transferred", _("Transferred")
        DECEASED = "deceased", _("Deceased")

    class Role(models.TextChoices):
        HEAD = "head", _("Head of household")
        SPOUSE = "spouse", _("Spouse")
        CHILD = "child", _("Child")
        OTHER = "other", _("Other")

    FINAL = ("transferred", "deceased")
    number = models.CharField(_("member number"), max_length=40, blank=True, editable=False)
    contact = models.ForeignKey(
        "omni_contacts.Contact", on_delete=models.PROTECT, related_name="+", verbose_name=_("person")
    )
    household = models.ForeignKey(Household, null=True, blank=True, on_delete=models.PROTECT, related_name="members")
    household_role = models.CharField(
        _("role in the household"), max_length=8, choices=Role.choices, default=Role.OTHER
    )
    sex = models.CharField(_("sex"), max_length=1, choices=[("f", _("Female")), ("m", _("Male"))], blank=True)
    birth_date = models.DateField(_("birth date"), null=True, blank=True)
    first_visit = models.DateField(_("first visit"), null=True, blank=True)
    joined_on = models.DateField(_("member since"), null=True, blank=True, editable=False)
    previous_church = models.CharField(_("previous church"), max_length=150, blank=True)
    occupation = models.CharField(_("occupation"), max_length=120, blank=True)
    skills = models.CharField(_("gifts and skills"), max_length=255, blank=True)
    status = models.CharField(
        _("status"), max_length=12, choices=Status.choices, default=Status.VISITOR, editable=False
    )
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["number"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""), name="church_member_number")
        ]

    def __str__(self) -> str:
        return f"{self.contact}"


class Group(VModel):
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    kind = models.ForeignKey(GroupKind, on_delete=models.PROTECT, related_name="+")
    leader = models.ForeignKey(Member, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    meeting = models.CharField(_("meeting day and place"), max_length=150, blank=True)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["name"]
        constraints = [unique_code("church_group")]

    def __str__(self) -> str:
        return self.name


class GroupMembership(VModel):
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="memberships")
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="groups")
    role = models.CharField(_("role"), max_length=60, default="Membre")
    joined_on = models.DateField(_("joined on"))
    left_on = models.DateField(_("left on"), null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["group", "member"], condition=Q(left_on__isnull=True), name="church_group_member_open"
            )
        ]


class SacramentRecord(VModel):
    """Entry of a parish register (baptism, marriage…): numbered per type and year, never deleted."""

    number = models.CharField(_("register number"), max_length=40, blank=True, editable=False)
    type = models.ForeignKey(SacramentType, on_delete=models.PROTECT, related_name="records")
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="sacraments")
    spouse = models.ForeignKey(
        Member, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("spouse (marriage)")
    )
    date = models.DateField(_("date"))
    place = models.CharField(_("place"), max_length=150, blank=True)
    officiant = models.CharField(_("officiant"), max_length=150)
    witnesses = models.CharField(_("witnesses / godparents"), max_length=255, blank=True)
    notes = models.TextField(_("notes"), blank=True)

    class Meta:
        ordering = ["-date"]


class Service(VModel):
    """A worship service or meeting, with its head count and its collections."""

    type = models.ForeignKey(ServiceType, on_delete=models.PROTECT, related_name="+")
    date = models.DateField(_("date"))
    theme = models.CharField(_("theme / text"), max_length=200, blank=True)
    preacher = models.CharField(_("preacher"), max_length=150, blank=True)
    men = models.PositiveIntegerField(_("men"), default=0)
    women = models.PositiveIntegerField(_("women"), default=0)
    children = models.PositiveIntegerField(_("children"), default=0)
    visitors = models.PositiveIntegerField(_("first-time visitors"), default=0)
    collected = money("collected", editable=False)

    class Meta:
        ordering = ["-date"]

    @property
    def headcount(self) -> int:
        return self.men + self.women + self.children

    def __str__(self) -> str:
        return f"{self.type} {self.date:%d/%m/%Y}"


class Attendance(VModel):
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="attendances")
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="attendances")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["service", "member"], name="church_attendance_once")]


class Contribution(VModel):
    class Method(models.TextChoices):
        CASH = "cash", _("Cash")
        MOBILE = "mobile", _("Mobile money")
        BANK = "bank", _("Bank transfer / cheque")
        KIND = "kind", _("In kind")

    class Status(models.TextChoices):
        RECORDED = "recorded", _("Recorded")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("cancelled",)
    number = models.CharField(_("receipt number"), max_length=40, blank=True, editable=False)
    member = models.ForeignKey(
        Member,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="gifts",
        verbose_name=_("giver (empty = anonymous)"),
    )
    fund = models.ForeignKey(Fund, on_delete=models.PROTECT, related_name="+")
    service = models.ForeignKey(Service, null=True, blank=True, on_delete=models.PROTECT, related_name="gifts")
    pledge = models.ForeignKey("Pledge", null=True, blank=True, on_delete=models.PROTECT, related_name="payments")
    campaign = models.ForeignKey("Campaign", null=True, blank=True, on_delete=models.PROTECT, related_name="gifts")
    posted_ref = models.CharField(_("accounting entry"), max_length=40, blank=True, editable=False)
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
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="church_gift_positive")]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        from .services import after_gift  # RG07 pledge paid and service collected kept in step

        after_gift(self)


class Pledge(VModel):
    """Promise of giving (building fund, mission…) followed by its payments."""

    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="pledges")
    fund = models.ForeignKey(Fund, on_delete=models.PROTECT, related_name="+")
    amount = money("amount promised")
    start = models.DateField(_("from"))
    end = models.DateField(_("until"))
    paid = money("paid", editable=False)

    class Meta:
        ordering = ["end"]


class PastoralVisit(VModel):
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="visits")
    date = models.DateField(_("date"))
    visitor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("visited by"),
    )
    reason = models.CharField(
        _("reason"), max_length=150, help_text=_("Illness, bereavement, new member, absence, counselling…")
    )
    notes = models.TextField(_("confidential notes"), blank=True)
    follow_up = models.DateField(_("follow-up on"), null=True, blank=True)

    class Meta:
        ordering = ["-date"]


class PrayerRequest(VModel):
    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        ANSWERED = "answered", _("Answered")
        CLOSED = "closed", _("Closed")

    FINAL = ("answered", "closed")
    member = models.ForeignKey(Member, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    requester = models.CharField(_("requester"), max_length=150, blank=True)
    subject = models.TextField(_("subject"))
    confidential = models.BooleanField(_("pastors only"), default=False)
    date = models.DateField(_("date"))
    testimony = models.TextField(_("testimony"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["-date"]


class Intercession(VModel):
    """E4 an intercessor who carries a prayer request."""

    prayer = models.ForeignKey(PrayerRequest, on_delete=models.CASCADE, related_name="intercessions")
    intercessor = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="+")
    since = models.DateField(_("since"))


# ── E1 integration of visitors ───────────────────────────────────────────────────────────────
class IntegrationPath(VReference):
    """Steps a newcomer goes through: welcome call, newcomers class, baptism class, joining a cell…"""

    is_default = models.BooleanField(_("given to every new visitor"), default=False)

    class Meta(VReference.Meta):
        constraints = [unique_code("church_integration_path")]


class IntegrationStep(VModel):
    path = models.ForeignKey(IntegrationPath, on_delete=models.CASCADE, related_name="steps")
    order = models.PositiveIntegerField(_("order"), default=1)
    name = models.CharField(_("step"), max_length=150)
    days_after = models.PositiveIntegerField(_("due days after the start"), default=7)

    class Meta:
        ordering = ["path", "order"]

    def __str__(self) -> str:
        return self.name


class Enrollment(VModel):
    class Status(models.TextChoices):
        RUNNING = "running", _("In progress")
        DONE = "done", _("Completed")
        DROPPED = "dropped", _("Dropped")

    FINAL = ("done", "dropped")
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="enrollments")
    path = models.ForeignKey(IntegrationPath, on_delete=models.PROTECT, related_name="+")
    started_on = models.DateField(_("started on"))
    mentor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("follow-up by"),
    )
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.RUNNING,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["-started_on"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        from .services import plan_steps  # RG13 the steps of the path are planned at once

        plan_steps(self)


class StepProgress(VModel):
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name="progress")
    step = models.ForeignKey(IntegrationStep, on_delete=models.PROTECT, related_name="+")
    due_on = models.DateField(_("due on"))
    done_on = models.DateField(_("done on"), null=True, blank=True)
    notes = models.CharField(_("notes"), max_length=255, blank=True)

    class Meta:
        ordering = ["enrollment", "due_on"]
        constraints = [models.UniqueConstraint(fields=["enrollment", "step"], name="church_step_once")]


class FollowUp(VModel):
    """A contact with a visitor or a member: call, visit, message."""

    class Channel(models.TextChoices):
        CALL = "call", _("Phone call")
        VISIT = "visit", _("Visit")
        SMS = "sms", _("SMS / WhatsApp")
        MEETING = "meeting", _("Meeting at church")

    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="follow_ups")
    date = models.DateField(_("date"))
    channel = models.CharField(_("channel"), max_length=8, choices=Channel.choices, default=Channel.CALL)
    by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                           related_name="+", verbose_name=_("by"))
    notes = models.TextField(_("notes"), blank=True)
    next_on = models.DateField(_("next contact on"), null=True, blank=True)

    class Meta:
        ordering = ["-date"]


# ── E2 prayer cells ──────────────────────────────────────────────────────────────────────────
class CellReport(VModel):
    """Weekly report of a cell (group of kind « cellule »)."""

    group = models.ForeignKey(Group, on_delete=models.PROTECT, related_name="reports")
    date = models.DateField(_("date"))
    topic = models.CharField(_("topic / guide of the week"), max_length=200, blank=True)
    present = models.PositiveIntegerField(_("members present"), default=0)
    guests = models.PositiveIntegerField(_("guests"), default=0)
    decisions = models.PositiveIntegerField(_("decisions for Christ"), default=0)
    offering = money("offering")
    notes = models.TextField(_("notes"), blank=True)

    class Meta:
        ordering = ["-date"]
        constraints = [models.UniqueConstraint(fields=["group", "date"], name="church_cell_report_once")]


class Oikos(VModel):
    """Relatives and friends a member prays for and invites (oikos)."""

    class Status(models.TextChoices):
        PRAYING = "praying", _("Praying for")
        INVITED = "invited", _("Invited")
        CAME = "came", _("Came to church")
        CONVERTED = "converted", _("Gave his life")

    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="oikos")
    name = models.CharField(_("name"), max_length=150)
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    relationship = models.CharField(_("relationship"), max_length=80, blank=True)
    stage = models.CharField(_("stage"), max_length=10, choices=Status.choices, default=Status.PRAYING)

    class Meta:
        ordering = ["member", "name"]


# ── E3 order of service and preaching ────────────────────────────────────────────────────────
class ServiceItem(VModel):
    class Kind(models.TextChoices):
        WORSHIP = "worship", _("Praise and worship")
        PRAYER = "prayer", _("Prayer")
        READING = "reading", _("Bible reading")
        ANNOUNCEMENT = "announcement", _("Announcements")
        OFFERING = "offering", _("Offering")
        SERMON = "sermon", _("Sermon")
        SACRAMENT = "sacrament", _("Sacrament / communion")
        BLESSING = "blessing", _("Blessing")

    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="items")
    order = models.PositiveIntegerField(_("order"), default=1)
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices)
    title = models.CharField(_("title / content"), max_length=200, blank=True)
    leader = models.CharField(_("led by"), max_length=150, blank=True)
    minutes = models.PositiveIntegerField(_("minutes"), default=10)

    class Meta:
        ordering = ["service", "order"]


class Sermon(VModel):
    service = models.ForeignKey(Service, null=True, blank=True, on_delete=models.PROTECT, related_name="sermons")
    date = models.DateField(_("date"))
    preacher = models.CharField(_("preacher"), max_length=150)
    title = models.CharField(_("title"), max_length=200)
    series = models.CharField(_("series"), max_length=150, blank=True)
    scripture = models.CharField(_("bible texts"), max_length=200)
    summary = models.TextField(_("summary"), blank=True)
    media_url = models.URLField(_("audio / video link"), blank=True)

    class Meta:
        ordering = ["-date"]

    def __str__(self) -> str:
        return self.title


# ── E4 pastoral appointments and counselling ─────────────────────────────────────────────────
class Appointment(VModel):
    class Status(models.TextChoices):
        BOOKED = "booked", _("Booked")
        DONE = "done", _("Held")
        CANCELLED = "cancelled", _("Cancelled")
        NO_SHOW = "no_show", _("Did not come")

    FINAL = ("done", "cancelled", "no_show")
    pastor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("pastor"))
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="appointments")
    starts_at = models.DateTimeField(_("date and time"))
    minutes = models.PositiveIntegerField(_("duration (minutes)"), default=30)
    place = models.CharField(_("place"), max_length=150, blank=True)
    reason = models.CharField(_("reason"), max_length=200)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.BOOKED,
                              editable=False)

    class Meta:
        ordering = ["starts_at"]


class CounselingNote(VModel):
    """Confidential: visible only with the counselling right."""

    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="+")
    appointment = models.ForeignKey(Appointment, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    date = models.DateField(_("date"))
    notes = models.TextField(_("confidential notes"))

    class Meta:
        ordering = ["-date"]


# ── E5 fundraising campaigns ─────────────────────────────────────────────────────────────────
class Campaign(VModel):
    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    fund = models.ForeignKey(Fund, on_delete=models.PROTECT, related_name="+")
    goal = money("goal")
    start = models.DateField(_("from"))
    end = models.DateField(_("until"))
    raised = money("raised", editable=False)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.OPEN, editable=False)

    class Meta:
        ordering = ["-start"]
        constraints = [unique_code("church_campaign")]

    def __str__(self) -> str:
        return self.name


# ── E6 network of churches ───────────────────────────────────────────────────────────────────
class ChurchTransfer(VModel):
    """A member who moves to another church of the network (another entity): his record follows him."""

    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="church_transfers")
    to_entity_id = models.PositiveIntegerField(_("church of destination"))
    to_member_ref = models.CharField(_("record in the new church"), max_length=40, editable=False)
    date = models.DateField(_("date"))
    letter = models.TextField(_("letter of recommendation"), blank=True)

    class Meta:
        ordering = ["-date"]


# ── E7 testimonies ───────────────────────────────────────────────────────────────────────────
class Testimony(VModel):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", _("Submitted")
        PUBLISHED = "published", _("Published")
        REJECTED = "rejected", _("Not published")

    FINAL = ("published", "rejected")
    member = models.ForeignKey(Member, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    author = models.CharField(_("author"), max_length=150, blank=True)
    title = models.CharField(_("title"), max_length=200)
    text = models.TextField(_("testimony"))
    date = models.DateField(_("date"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.SUBMITTED,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["-date"]


MONEY_ZERO = Decimal("0")
