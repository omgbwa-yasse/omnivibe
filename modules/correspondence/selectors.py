"""Reads of the mail register: visibility, filters, allowed actions (A11, A12)."""
from __future__ import annotations

from django.db.models import Q, QuerySet
from django.utils import timezone

from omni.core.permissions import filter_queryset, has_perm

from . import permissions as perms
from .models import Mail

S = Mail.Status
OPEN = (S.REGISTERED, S.ASSIGNED, S.IN_PROGRESS)


def visible_mails(user) -> QuerySet[Mail]:
    """Mails the user may view: entity-wide, or only their unit for unit-scoped positions."""
    qs = Mail.objects.select_related("correspondent", "assigned_unit", "in_reply_to", "reply")
    return filter_queryset(qs, user, perms.VIEW, unit_field="assigned_unit_id")


def filter_mails(qs: QuerySet[Mail], params) -> QuerySet[Mail]:
    """Register filters. `view=open|overdue` are named views of the mail desk."""
    if entity := params.get("entity"):
        qs = qs.filter(entity_id=entity)
    if direction := params.get("direction"):
        qs = qs.filter(direction=direction)
    if status := params.get("status__in") or params.get("status"):
        qs = qs.filter(status__in=status.split(","))
    if priority := params.get("priority"):
        qs = qs.filter(priority=priority)
    if unit := params.get("assigned_unit_id"):
        qs = qs.filter(assigned_unit_id=unit)
    if correspondent := params.get("correspondent_id"):
        qs = qs.filter(correspondent_id=correspondent)
    if reply_to := params.get("in_reply_to_id"):
        qs = qs.filter(in_reply_to_id=reply_to)
    if q := params.get("subject__icontains") or params.get("q"):
        qs = qs.filter(Q(subject__icontains=q) | Q(number__icontains=q))
    view = params.get("view")
    if view == "open":
        qs = qs.filter(status__in=OPEN)
    elif view == "overdue":
        qs = qs.filter(status__in=OPEN, due_on__lt=timezone.localdate())
    ordering = params.get("ordering") or "-date,-number"
    allowed = {"date", "-date", "number", "-number", "due_on", "-due_on", "status", "-status"}
    return qs.order_by(*[o for o in ordering.split(",") if o in allowed] or ["-date", "-number"])


def reply_of(mail: Mail) -> Mail | None:
    """The outgoing answer of an incoming mail, if any (reverse one-to-one, no exception)."""
    try:
        return mail.reply
    except Mail.reply.RelatedObjectDoesNotExist:
        return None


def can_see_confidential(user, mail: Mail) -> bool:
    return not mail.confidential or has_perm(user, perms.VIEW_CONFIDENTIAL, entity_id=mail.entity_id,
                                             unit_id=mail.assigned_unit_id)


def allowed_actions(user, mail: Mail) -> list[str]:
    """Actions the user can do now on this mail (state diagram ∩ rights). Drives the buttons."""
    def can(p: str) -> bool:
        return has_perm(user, p, entity_id=mail.entity_id, unit_id=mail.assigned_unit_id)

    incoming = mail.direction == Mail.Direction.INCOMING
    has_reply = reply_of(mail) is not None
    rules = {
        "assign": incoming and mail.status in OPEN and can(perms.ASSIGN),
        "set_due_date": not mail.is_final and mail.status != S.ANSWERED and can(perms.ASSIGN),
        "start": incoming and mail.status == S.ASSIGNED and can(perms.PROCESS),
        "answer": incoming and mail.status in (S.ASSIGNED, S.IN_PROGRESS) and not has_reply
                  and can(perms.PROCESS) and can(perms.ADD),
        "close": (mail.status in (S.IN_PROGRESS, S.ANSWERED) if incoming else mail.status == S.REGISTERED)
                 and can(perms.CLOSE),
        "dismiss": incoming and mail.status in OPEN and can(perms.DISMISS),
        "update": not mail.is_final and can(perms.CHANGE),
    }
    return [a for a, ok in rules.items() if ok]
