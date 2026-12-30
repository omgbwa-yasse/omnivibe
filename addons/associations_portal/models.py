from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from modules.associations.models import DuesScale
from omni.vertical import VModel, VReference, money, unique_code


class PortalAccount(VModel):
    class Status(models.TextChoices):
        INVITED = "invited", _("Invited")
        ACTIVE = "active", _("Active")
        BLOCKED = "blocked", _("Blocked")

    member = models.ForeignKey("omni_associations.Member", on_delete=models.CASCADE, related_name="+")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="association_portal_accounts",
        verbose_name=_("user account"),
    )
    email = models.EmailField(_("email"))
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.INVITED)
    last_login = models.DateTimeField(_("last login"), null=True, blank=True)

    class Meta:
        ordering = ["member"]
        constraints = [models.UniqueConstraint(fields=["member"], name="assoc_portal_member_once")]


class Area(models.TextChoices):
    """Part of the daily management of an association, done by its members in the portal."""

    MEMBERS = "members", _("Members")
    FINANCES = "finances", _("Finances")
    GOVERNANCE = "governance", _("Meetings and elections")
    LIFE = "life", _("Association life")
    SOLIDARITY = "solidarity", _("Solidarity")
    DOCUMENTS = "documents", _("Documents")


class PortalProfile(VReference):
    """Named set of management areas (manager, treasurer, secretary…), defined by the administrator."""

    members = models.BooleanField(_("manages the members"), default=False)
    finances = models.BooleanField(_("manages the finances"), default=False)
    governance = models.BooleanField(_("manages meetings and elections"), default=False)
    life = models.BooleanField(_("manages association life"), default=False)
    solidarity = models.BooleanField(_("manages solidarity"), default=False)
    documents = models.BooleanField(_("manages the documents"), default=False)
    can_delegate = models.BooleanField(_("can delegate these rights to other members"), default=False)

    class Meta(VReference.Meta):
        constraints = [unique_code("assoc_portal_profile")]

    @property
    def areas(self) -> set[str]:
        return {a for a in Area.values if getattr(self, a)}


class MemberRight(VModel):
    """The administrator gives a profile to a member, inside the member's own association."""

    member = models.ForeignKey("omni_associations.Member", on_delete=models.CASCADE, related_name="+",
                               verbose_name=_("member"))
    profile = models.ForeignKey(PortalProfile, on_delete=models.PROTECT, related_name="rights",
                                verbose_name=_("portal profile"))
    valid_until = models.DateField(_("valid until"), null=True, blank=True)

    class Meta:
        ordering = ["member", "profile"]
        constraints = [models.UniqueConstraint(fields=["member", "profile"], condition=Q(archived_at__isnull=True),
                                               name="assoc_portal_right_once")]


class Delegation(VModel):
    """A manager lends one of his own areas to another member; it stops when the manager loses it (services)."""

    grantor = models.ForeignKey("omni_associations.Member", on_delete=models.CASCADE, related_name="+")
    member = models.ForeignKey("omni_associations.Member", on_delete=models.CASCADE, related_name="+")
    area = models.CharField(_("area"), max_length=12, choices=Area.choices)
    valid_until = models.DateField(_("valid until"), null=True, blank=True)

    class Meta:
        ordering = ["member", "area"]
        constraints = [models.UniqueConstraint(fields=["grantor", "member", "area"],
                                               condition=Q(archived_at__isnull=True),
                                               name="assoc_portal_delegation_once")]


class MeetingReply(VModel):
    """What a member announces before a meeting. It never counts for the quorum: the attendance sheet does."""

    class Intention(models.TextChoices):
        PRESENT = "present", _("Will attend")
        ABSENT = "absent", _("Will not attend")

    meeting = models.ForeignKey("omni_associations.Meeting", on_delete=models.CASCADE, related_name="+",
                                verbose_name=_("meeting"))
    member = models.ForeignKey("omni_associations.Member", on_delete=models.CASCADE, related_name="+",
                               verbose_name=_("member"))
    intention = models.CharField(_("reply"), max_length=8, choices=Intention.choices)

    class Meta:
        ordering = ["meeting", "member"]
        constraints = [models.UniqueConstraint(fields=["meeting", "member"], name="assoc_meeting_reply_once")]


class ActivityRegistration(VModel):
    """A member registered for an activity; the row stays when the registration is cancelled."""

    class Status(models.TextChoices):
        REGISTERED = "registered", _("Registered")
        CANCELLED = "cancelled", _("Cancelled")

    activity = models.ForeignKey("omni_associations.Activity", on_delete=models.CASCADE, related_name="+",
                                 verbose_name=_("activity"))
    member = models.ForeignKey("omni_associations.Member", on_delete=models.CASCADE, related_name="+",
                               verbose_name=_("member"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.REGISTERED,
                              editable=False)

    class Meta:
        ordering = ["activity", "member"]
        constraints = [models.UniqueConstraint(fields=["activity", "member"], name="assoc_activity_registration_once")]


class DuesPledge(VModel):
    """A member promises to pay dues. Nothing is owed until the treasurer accepts: only then is a dues line created."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        ACCEPTED = "accepted", _("Accepted")
        DECLINED = "declined", _("Declined")
        WITHDRAWN = "withdrawn", _("Withdrawn")

    member = models.ForeignKey("omni_associations.Member", on_delete=models.CASCADE, related_name="+",
                               verbose_name=_("member"))
    label = models.CharField(_("label"), max_length=120)
    period = models.CharField(_("period"), max_length=10, choices=DuesScale.Period.choices,
                              default=DuesScale.Period.MONTHLY)
    amount = money("amount")
    due_date = models.DateField(_("due date"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PENDING,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)
    line = models.OneToOneField("omni_associations.DuesLine", null=True, blank=True, editable=False,
                                on_delete=models.SET_NULL, related_name="+", verbose_name=_("dues line"))

    class Meta:
        ordering = ["-id"]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="assoc_dues_pledge_positive")]

    def __str__(self) -> str:
        return self.label
