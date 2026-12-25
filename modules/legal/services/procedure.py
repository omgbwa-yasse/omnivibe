"""Hearings, deadlines, costs (F05, F06, F07) and the daily reminders (F12)."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import is_enabled
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import Cost, Deadline, DeadlineRule, Hearing, Matter
from ..selectors import handles
from ._common import log, required
from .matters import _active, _jurisdiction, _managers, _members, money, note

H = Hearing.Status
D = Deadline.Status


def _matter_for(actor, matter: Matter) -> Matter:
    m = Matter.objects.select_for_update().get(pk=matter.pk)
    _active(m)
    if not handles(actor, m):
        raise PermissionDenied(perms.HANDLE)
    return m


def _aware(value: dt.datetime) -> dt.datetime:
    return timezone.make_aware(value) if timezone.is_naive(value) else value


@transaction.atomic
def add_hearing(*, actor, matter: Matter, starts_at: dt.datetime, kind: str = Hearing.Kind.HEARING,
                jurisdiction_id=None, room: str = "") -> Hearing:
    """B04 — F05."""
    m = _matter_for(actor, matter)
    if kind not in Hearing.Kind.values:
        raise ValidationError({"kind": [_("Unknown kind.")]})
    h = Hearing.objects.create(entity_id=m.entity_id, matter=m, starts_at=_aware(starts_at), kind=kind,
                               jurisdiction=_jurisdiction(m.entity_id, jurisdiction_id) or m.jurisdiction,
                               room=room.strip()[:120], created_by=actor)
    note(m, actor, _("Hearing scheduled on %(d)s.") % {"d": timezone.localtime(h.starts_at).strftime("%d/%m/%Y %H:%M")})
    log(m, actor, "legal.hearing_added", starts_at=h.starts_at.isoformat())
    return h


def _hearing(actor, hearing: Hearing) -> tuple[Hearing, Matter]:
    h = Hearing.objects.select_for_update().get(pk=hearing.pk)
    m = _matter_for(actor, h.matter)
    if h.status != H.SCHEDULED:
        raise InvalidTransition(h.status, "")
    return h, m


@transaction.atomic
def hold_hearing(*, actor, hearing: Hearing, report: str) -> Hearing:
    """B05 — the hearing took place; a report is required."""
    h, m = _hearing(actor, hearing)
    if h.starts_at > timezone.now() + dt.timedelta(days=1):
        raise ValidationError({"report": [_("This hearing has not taken place yet.")]})
    h.report, h.status = required(report, "report", _("Write what happened.")), H.HELD
    h.save(update_fields=["report", "status", "updated_at"])
    note(m, actor, _("Hearing held: %(r)s") % {"r": h.report})
    log(m, actor, "legal.hearing_held", hearing=str(h.id))
    return h


@transaction.atomic
def postpone_hearing(*, actor, hearing: Hearing, new_start: dt.datetime, reason: str = "") -> Hearing:
    """B06 — RG05: the next hearing is created and linked."""
    h, m = _hearing(actor, hearing)
    new_start = _aware(new_start)
    if new_start <= h.starts_at:
        raise ValidationError({"new_start": [_("The new date must be after the current one.")]})
    nxt = Hearing.objects.create(entity_id=m.entity_id, matter=m, starts_at=new_start, kind=h.kind,
                                 jurisdiction=h.jurisdiction, room=h.room, created_by=actor)
    h.status, h.reason, h.postponed_to = H.POSTPONED, reason.strip(), nxt
    h.save(update_fields=["status", "reason", "postponed_to", "updated_at"])
    note(m, actor, _("Hearing postponed to %(d)s.") % {"d": timezone.localtime(new_start).strftime("%d/%m/%Y %H:%M")})
    log(m, actor, "legal.hearing_postponed", to=new_start.isoformat())
    return nxt


@transaction.atomic
def cancel_hearing(*, actor, hearing: Hearing, reason: str) -> Hearing:
    h, m = _hearing(actor, hearing)
    h.status, h.reason = H.CANCELLED, required(reason, "reason", _("Give the reason."))
    h.save(update_fields=["status", "reason", "updated_at"])
    note(m, actor, _("Hearing cancelled: %(r)s") % {"r": h.reason})
    log(m, actor, "legal.hearing_cancelled")
    return h


@transaction.atomic
def add_deadline(*, actor, matter: Matter, title: str = "", due_on: dt.date | None = None,
                 kind: str = Deadline.Kind.OTHER, owner_id: int | None = None, rule_id=None,
                 start_on: dt.date | None = None) -> Deadline:
    """B07 — F06. With a rule and a start date the due date is computed (an explicit due date wins)."""
    from .references import compute_due
    m = _matter_for(actor, matter)
    rule = None
    if rule_id:
        rule = DeadlineRule.objects.filter(pk=rule_id, entity_id=m.entity_id, is_active=True).first()
        if rule is None:
            raise ValidationError({"rule_id": [_("Unknown deadline rule.")]})
        if start_on is None and due_on is None:
            raise ValidationError({"start_on": [_("Give the date the time limit runs from.")]})
        kind, title = rule.kind, (title or "").strip() or rule.label()
        if due_on is None:
            due_on = compute_due(m.entity_id, rule, start_on)
    if due_on is None:
        raise ValidationError({"due_on": [_("Give the due date.")]})
    if kind not in Deadline.Kind.values:
        raise ValidationError({"kind": [_("Unknown kind.")]})
    owner_id = owner_id or m.owner_id or actor.pk
    if owner_id not in _members(m.entity_id):
        raise ValidationError({"owner_id": [_("Choose a member of the entity.")]})
    d = Deadline.objects.create(entity_id=m.entity_id, matter=m, title=required(title, "title", _("Give a title.")),
                                kind=kind, due_on=due_on, owner_id=owner_id, rule=rule, start_on=start_on,
                                created_by=actor)
    note(m, actor, _("Deadline “%(t)s” on %(d)s.") % {"t": d.title, "d": due_on.strftime("%d/%m/%Y")})
    log(m, actor, "legal.deadline_added", due_on=due_on.isoformat(), rule=rule.code if rule else None)
    return d


def _deadline(actor, deadline: Deadline) -> tuple[Deadline, Matter]:
    d = Deadline.objects.select_for_update().get(pk=deadline.pk)
    m = _matter_for(actor, d.matter)
    if d.status != D.OPEN:
        raise InvalidTransition(d.status, "")
    return d, m


@transaction.atomic
def complete_deadline(*, actor, deadline: Deadline, done_on: dt.date | None = None) -> Deadline:
    d, m = _deadline(actor, deadline)
    d.status, d.done_on = D.DONE, done_on or timezone.localdate()
    d.save(update_fields=["status", "done_on", "updated_at"])
    note(m, actor, _("Deadline “%(t)s” met.") % {"t": d.title})
    log(m, actor, "legal.deadline_done", deadline=str(d.id))
    return d


@transaction.atomic
def drop_deadline(*, actor, deadline: Deadline, reason: str) -> Deadline:
    d, m = _deadline(actor, deadline)
    d.status, d.reason = D.DROPPED, required(reason, "reason", _("Give the reason."))
    d.save(update_fields=["status", "reason", "updated_at"])
    note(m, actor, _("Deadline “%(t)s” dropped: %(r)s") % {"t": d.title, "r": d.reason})
    log(m, actor, "legal.deadline_dropped", deadline=str(d.id))
    return d


@transaction.atomic
def add_cost(*, actor, matter: Matter, kind: str, amount, spent_on: dt.date, supplier_id=None, reference: str = "",
             label: str = "", paid: bool = False) -> Cost:
    """F07."""
    from modules.contacts.models import Contact
    m = _matter_for(actor, matter)
    if kind not in Cost.Kind.values:
        raise ValidationError({"kind": [_("Unknown kind.")]})
    value = money(amount, "amount")
    if value <= 0:
        raise ValidationError({"amount": [_("Enter a positive amount.")]})
    supplier = None
    if supplier_id:
        supplier = Contact.objects.filter(pk=supplier_id, entity_id=m.entity_id).first()
        if supplier is None:
            raise ValidationError({"supplier_id": [_("Choose a contact of the entity.")]})
    c = Cost.objects.create(entity_id=m.entity_id, matter=m, kind=kind, amount=value, spent_on=spent_on,
                            supplier=supplier, reference=reference.strip()[:80], label=label.strip()[:200],
                            paid=bool(paid), created_by=actor)
    log(m, actor, "legal.cost_added", kind=kind, amount=str(value))
    return c


@transaction.atomic
def mark_cost_paid(*, actor, cost: Cost) -> Cost:
    c = Cost.objects.select_for_update().get(pk=cost.pk)
    m = _matter_for(actor, c.matter)
    c.paid = True
    c.save(update_fields=["paid", "updated_at"])
    log(m, actor, "legal.cost_paid", cost=str(c.id))
    return c


def _team(m: Matter) -> list[int]:
    return sorted({*([m.owner_id] if m.owner_id else []), *m.members.values_list("pk", flat=True)})


def daily(today: dt.date | None = None) -> dict[str, int]:
    """F12 — deadline reminders (P03) and overdue alerts, hearing reminders (P05), reviews (P07). Once a day each."""
    today = today or timezone.localdate()
    out = {"deadline_reminders": 0, "overdue": 0, "hearings": 0, "reviews": 0}
    for d in Deadline.objects.filter(status=D.OPEN, matter__status__in=Matter.ACTIVE).exclude(last_reminder=today) \
            .select_related("matter"):
        m = d.matter
        if not is_enabled("legal", m.entity_id):
            continue
        left = (d.due_on - today).days
        if left < 0:
            event, key = events.DEADLINE_OVERDUE, "overdue"
            recipients = sorted({*([d.owner_id] if d.owner_id else []), *_team(m), *_managers(m)})
            title = _("Deadline overdue in %(n)s: %(t)s") % {"n": m.number, "t": d.title}
        elif left in conf.deadline_reminder_days(m.entity_id):
            event, key = events.DEADLINE_REMINDER, "deadline_reminders"
            recipients = sorted({*([d.owner_id] if d.owner_id else []), *_team(m)})
            title = _("Deadline in %(k)s day(s) for %(n)s: %(t)s") % {"k": left, "n": m.number, "t": d.title}
        else:
            continue
        with transaction.atomic():
            Deadline.objects.filter(pk=d.pk).update(last_reminder=today)
            events.emit(event, **events.payload(m, None, recipient_ids=recipients, due_on=d.due_on.isoformat(),
                                                title=title))
        out[key] += 1
    for h in Hearing.objects.filter(status=H.SCHEDULED, matter__status__in=Matter.ACTIVE).exclude(
            last_reminder=today).select_related("matter"):
        m = h.matter
        if not is_enabled("legal", m.entity_id):
            continue
        if (timezone.localtime(h.starts_at).date() - today).days != conf.hearing_reminder_days(m.entity_id):
            continue
        with transaction.atomic():
            Hearing.objects.filter(pk=h.pk).update(last_reminder=today)
            events.emit(events.HEARING_REMINDER, **events.payload(
                m, None, recipient_ids=_team(m), starts_at=h.starts_at.isoformat(),
                title=_("Hearing on %(d)s for %(n)s") % {
                    "d": timezone.localtime(h.starts_at).strftime("%d/%m %H:%M"), "n": m.number}))
        out["hearings"] += 1
    for m in Matter.objects.filter(status=Matter.Status.OPEN, next_review_on__lte=today).exclude(
            last_review_reminder=today):
        if not is_enabled("legal", m.entity_id) or not m.owner_id:
            continue
        with transaction.atomic():
            Matter.objects.filter(pk=m.pk).update(last_review_reminder=today)
            events.emit(events.REVIEW_DUE, **events.payload(
                m, None, recipient_ids=[m.owner_id], title=_("Review the risk of %(n)s") % {"n": m.number}))
        out["reviews"] += 1
    return out
