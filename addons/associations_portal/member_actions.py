"""What a member does from the portal: answer a meeting, register for an activity, volunteer, vote."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal, InvalidOperation

from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.associations.addons import addon_on
from omni.core import audit

from .models import ActivityRegistration, DuesPledge, MeetingReply

UPCOMING_ACTIVITY = ("planned", "running")
UPCOMING_MEETING = ("planned", "convened")


def check_member(member) -> None:
    if member.status != "active":
        raise ValidationError(_("Only an active member can do this."))


def _number(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _save(model, *, user, action: str, entity_id: int, lookup: dict, values: dict):
    row, created = model.objects.update_or_create(
        **lookup, defaults={**values, "updated_by": user},
        create_defaults={**values, "entity_id": entity_id, "created_by": user, "updated_by": user})
    audit.log(actor=user, action=action, obj=row, data=values)
    return row


@transaction.atomic
def reply_meeting(*, account, meeting_id, intention: str) -> MeetingReply:
    member = account.member
    check_member(member)
    if intention not in MeetingReply.Intention.values:
        raise ValidationError({"intention": [_("Answer present or absent.")]})
    meeting = member.association.meetings.filter(
        pk=_number(meeting_id), status__in=UPCOMING_MEETING, starts_at__gt=timezone.now(),
        archived_at__isnull=True).first()
    if meeting is None:
        raise ValidationError(_("This meeting no longer takes answers."))
    return _save(MeetingReply, user=account.user, action="reply", entity_id=account.entity_id,
                 lookup={"meeting": meeting, "member": member}, values={"intention": intention})


@transaction.atomic
def register_activity(*, account, activity_id, cancel: bool = False) -> ActivityRegistration:
    member = account.member
    check_member(member)
    activity = member.association.activities.filter(
        pk=_number(activity_id), status__in=UPCOMING_ACTIVITY, start__gte=timezone.localdate(),
        archived_at__isnull=True).first()
    if activity is None:
        raise ValidationError(_("This activity no longer takes registrations."))
    lookup = {"activity": activity, "member": member}
    if cancel and not ActivityRegistration.objects.filter(**lookup, status="registered").exists():
        raise ValidationError(_("You are not registered for this activity."))
    return _save(ActivityRegistration, user=account.user, action="unregister" if cancel else "register",
                 entity_id=account.entity_id, lookup=lookup,
                 values={"status": "cancelled" if cancel else "registered"})


PLEDGE_PERIODS = ("monthly", "quarterly", "yearly")


@transaction.atomic
def pledge_dues(*, account, data) -> DuesPledge:
    """The member promises an amount; the treasurer accepts or declines it."""
    member = type(account.member).objects.select_for_update().get(pk=account.member_id)   # no double click
    check_member(member)
    label = str(data.get("label") or "").strip()
    if not label:
        raise ValidationError({"label": [_("Say what the promise is for.")]})
    if data.get("period") not in PLEDGE_PERIODS:
        raise ValidationError({"period": [_("Choose monthly, quarterly or yearly.")]})
    try:
        amount = Decimal(str(data.get("amount") or "").strip())
    except InvalidOperation:
        amount = Decimal("0")
    if not amount.is_finite() or amount <= 0:
        raise ValidationError({"amount": [_("The amount must be positive.")]})
    try:
        due_date = dt.date.fromisoformat(str(data.get("due_date") or ""))
    except ValueError:
        raise ValidationError({"due_date": [_("Enter a valid date.")]}) from None
    if due_date < timezone.localdate():
        raise ValidationError({"due_date": [_("The date is in the past.")]})
    if DuesPledge.objects.filter(member=member, status="pending", label__iexact=label,
                                 archived_at__isnull=True).exists():
        raise ValidationError({"label": [_("This promise is already waiting for the treasurer.")]})
    row = DuesPledge(entity_id=account.entity_id, member=member, label=label, period=data["period"], amount=amount,
                     due_date=due_date, created_by=account.user, updated_by=account.user)
    row.full_clean()
    row.save()
    audit.log(actor=account.user, action="pledge", obj=row, data={"amount": str(amount), "label": label})
    return row


@transaction.atomic
def withdraw_pledge(*, account, pledge_id) -> DuesPledge:
    row = DuesPledge.objects.select_for_update().filter(
        pk=_number(pledge_id), member_id=account.member_id, status="pending", archived_at__isnull=True).first()
    if row is None:
        raise ValidationError(_("This promise can no longer be withdrawn."))
    row.status, row.updated_by = "withdrawn", account.user
    row.save(update_fields=["status", "updated_by", "updated_at"])
    audit.log(actor=account.user, action="withdraw", obj=row)
    return row


def _addon(name: str, member):
    """Services of a sister add-on, when it is installed and on for this association."""
    if not apps.is_installed(f"addons.{name}") or not addon_on(name, member.association):
        raise ValidationError(_("This add-on is not enabled for this association."))
    from importlib import import_module
    return import_module(f"addons.{name}.services")


def volunteer(*, account, mission_id, cancel: bool = False):
    check_member(account.member)
    services = _addon("associations_volunteers", account.member)
    act = services.withdraw if cancel else services.apply
    return act(mission_id=_number(mission_id), member=account.member, user=account.user)


def vote(*, account, ballot_id, choices, code: str = ""):
    check_member(account.member)
    return _addon("associations_elections", account.member).vote(
        ballot_id=_number(ballot_id), member=account.member, user=account.user, choices=choices, code=code)


# ── State shown in the portal ────────────────────────────────────────────────────────────────
def pledges(member) -> list[dict]:
    """Promises not turned into dues; the accepted ones are shown among the dues."""
    return [{"id": p.pk, "label": p.label, "amount": str(p.amount), "due_date": p.due_date.isoformat(),
             "status": p.status, "reason": p.status_reason}
            for p in DuesPledge.objects.filter(member=member, status__in=("pending", "declined"),
                                               archived_at__isnull=True)[:10]]


def replies(member, meetings) -> dict[int, str]:
    return dict(MeetingReply.objects.filter(member=member, meeting__in=meetings).values_list("meeting_id", "intention"))


def registrations(member, activities) -> tuple[set[int], dict[int, int]]:
    """Activities the member is registered for, and number of registered members per activity."""
    mine: set[int] = set()
    count: dict[int, int] = {}
    for activity_id, member_id in ActivityRegistration.objects.filter(
            activity__in=activities, status="registered").values_list("activity_id", "member_id"):
        count[activity_id] = count.get(activity_id, 0) + 1
        if member_id == member.pk:
            mine.add(activity_id)
    return mine, count
