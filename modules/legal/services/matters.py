"""Matters (F02, F03, F04, F08, F09, F10). Public interface for other modules: `request_advice`."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import ensure_enabled
from omni.core.errors import InvalidTransition
from omni.core.models import Entity, Unit
from omni.core.permissions import PermissionDenied, ensure_perm, entity_members, has_perm

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import Deadline, Hearing, Jurisdiction, Kind, Matter, MatterNote, MatterParty, MatterType
from ..selectors import handles, manages
from ._common import log, required, save

S = Matter.Status
MONEY_FIELDS = ("claimed_amount", "provision_amount")


def money(value, field: str) -> Decimal:
    """RG09."""
    if value in (None, ""):
        return Decimal("0")
    try:
        d = Decimal(str(value)).quantize(Decimal("0.01"))
    except InvalidOperation:
        raise ValidationError({field: [_("Enter an amount.")]}) from None
    if d < 0:
        raise ValidationError({field: [_("The amount cannot be negative.")]})
    return d


def _members(entity_id: int) -> set[int]:
    return {u.pk for u in entity_members(entity_id)}


def _managers(m: Matter) -> list[int]:
    perm = perms.ADMIN if m.confidential else perms.MANAGE
    return [u.pk for u in entity_members(m.entity_id) if has_perm(u, perm, entity_id=m.entity_id, unit_id=m.unit_id)]


def note(m: Matter, actor, text: str, *, internal: bool = True, automatic: bool = True) -> MatterNote:
    """F09 — journal entry; every transition writes one."""
    author = actor if getattr(actor, "is_authenticated", False) else None
    return MatterNote.objects.create(entity_id=m.entity_id, matter=m, author=author, at=timezone.now(), text=text,
                                     internal=internal, automatic=automatic, created_by=author)


def _review_on(m: Matter) -> dt.date | None:
    days = m.type.review_days if m.type.review_days is not None else conf.review_days(m.entity_id)
    return timezone.localdate() + dt.timedelta(days=days) if days and m.kind != Kind.ADVICE else None


def _check_risk(entity_id: int, risk: str, provision: Decimal) -> None:
    """RG04 — IAS 37: an obligation judged probable is provisioned."""
    if risk not in Matter.Risk.values:
        raise ValidationError({"risk": [_("Unknown risk level.")]})
    if risk == Matter.Risk.PROBABLE and provision <= 0 and conf.provision_required(entity_id):
        raise ValidationError({"provision_amount": [_("A probable risk needs a provision.")]})


def _unit(entity_id: int, unit_id) -> Unit | None:
    if not unit_id:
        return None
    unit = Unit.objects.filter(pk=unit_id, entity_id=entity_id).first()
    if unit is None:
        raise ValidationError({"unit_id": [_("Unknown unit.")]})
    return unit


def _jurisdiction(entity_id: int, jurisdiction_id) -> Jurisdiction | None:
    if not jurisdiction_id:
        return None
    j = Jurisdiction.objects.filter(pk=jurisdiction_id, entity_id=entity_id, is_active=True).first()
    if j is None:
        raise ValidationError({"jurisdiction_id": [_("Unknown jurisdiction.")]})
    return j


def _new(*, actor, entity: Entity, mtype: MatterType, status: str, **fields) -> Matter:
    m = Matter.objects.create(
        entity=entity, number=next_number_for(entity, mtype), type=mtype, kind=mtype.kind, status=status,
        currency=entity.currency or "XAF", created_by=actor, updated_by=actor, **fields)
    return m


def next_number_for(entity: Entity, mtype: MatterType) -> str:
    from omni.core.sequences import next_number
    return next_number(name="matter", pattern=conf.pattern(entity.id), entity=entity, on=timezone.localdate(),
                       type_code=mtype.prefix)


@transaction.atomic
def open_matter(*, actor, entity_id: int, type_id, title: str, description: str = "", unit_id=None,
                owner_id: int | None = None, confidential: bool = False, jurisdiction_id=None,
                court_reference: str = "", our_role: str = Matter.Role.OTHER, claimed_amount=None,
                risk: str = Matter.Risk.POSSIBLE, provision_amount=None) -> Matter:
    """B01 — F02, RG01, RG04."""
    ensure_enabled("legal", entity_id)
    unit = _unit(entity_id, unit_id)
    ensure_perm(actor, perms.HANDLE, entity_id=entity_id, unit_id=unit.id if unit else None)
    mtype = MatterType.objects.filter(pk=type_id, entity_id=entity_id, is_active=True).first()
    if mtype is None:
        raise ValidationError({"type_id": [_("Choose an active matter type.")]})
    owner_id = owner_id or actor.pk
    if owner_id not in _members(entity_id):
        raise ValidationError({"owner_id": [_("Choose a member of the entity.")]})
    if our_role not in Matter.Role.values:
        raise ValidationError({"our_role": [_("Unknown role.")]})
    claimed, provision = money(claimed_amount, "claimed_amount"), money(provision_amount, "provision_amount")
    _check_risk(entity_id, risk, provision)
    m = _new(actor=actor, entity=Entity.objects.get(pk=entity_id), mtype=mtype, status=S.OPEN,
             title=required(title, "title", _("Give a title.")), description=description.strip(), unit=unit,
             owner_id=owner_id, confidential=bool(confidential),
             jurisdiction=_jurisdiction(entity_id, jurisdiction_id), court_reference=court_reference.strip()[:80],
             our_role=our_role, claimed_amount=claimed, risk=risk, provision_amount=provision,
             opened_at=timezone.now())
    m.next_review_on = _review_on(m)
    m.save(update_fields=["next_review_on"])
    if owner_id != actor.pk:
        m.members.add(actor)
    note(m, actor, _("Matter opened."))
    log(m, actor, "legal.opened", type=mtype.code)
    events.emit(events.OPENED, **events.payload(m, actor))
    if provision:
        events.emit(events.PROVISION_CHANGED, **events.payload(m, actor, provision=str(provision), previous="0.00",
                                                               currency=m.currency))
    if owner_id != actor.pk:
        events.emit(events.ASSIGNED, **events.payload(m, actor, recipient_ids=[owner_id],
                                                      title=_("Legal matter %(n)s assigned to you") % {"n": m.number}))
    return m


@transaction.atomic
def request_advice(*, actor, entity_id: int, title: str, question: str, unit_id=None,
                   wanted_by: dt.date | None = None, confidential: bool = False) -> Matter:
    """A01 — F03. Public interface: any employee asks the legal team."""
    ensure_enabled("legal", entity_id)
    ensure_perm(actor, perms.REQUEST, entity_id=entity_id)
    mtype = MatterType.objects.filter(entity_id=entity_id, code=conf.advice_type_code(entity_id),
                                      is_active=True).first()
    if mtype is None:
        raise ValidationError({"type": [_("The legal team has not set up advice requests yet.")]})
    if wanted_by and wanted_by < timezone.localdate():
        raise ValidationError({"wanted_by": [_("The date is in the past.")]})
    m = _new(actor=actor, entity=Entity.objects.get(pk=entity_id), mtype=mtype, status=S.REQUESTED,
             title=required(title, "title", _("Give a subject.")),
             description=required(question, "question", _("Write your question.")),
             unit=_unit(entity_id, unit_id), requester=actor, wanted_by=wanted_by, confidential=bool(confidential),
             risk=Matter.Risk.REMOTE)
    note(m, actor, _("Advice requested."), internal=False)
    log(m, actor, "legal.advice_requested")
    events.emit(events.ADVICE_REQUESTED, **events.payload(
        m, actor, recipient_ids=[u for u in _managers(m) if u != actor.pk],
        title=_("New legal advice request %(n)s") % {"n": m.number}))
    return m


def _locked(m: Matter) -> Matter:
    return Matter.objects.select_for_update().select_related("type").get(pk=m.pk)


def _require(ok: bool, perm: str) -> None:
    if not ok:
        raise PermissionDenied(perm)


def _active(m: Matter, to: str = "") -> None:
    """RG08."""
    if m.status not in Matter.ACTIVE:
        raise InvalidTransition(m.status, to or m.status)


@transaction.atomic
def assign_matter(*, actor, matter: Matter, owner_id: int) -> Matter:
    """A02 — take a request (or change the owner)."""
    m = _locked(matter)
    if m.status not in (S.REQUESTED, S.OPEN):
        raise InvalidTransition(m.status, S.OPEN)
    self_take = owner_id == actor.pk and m.status == S.REQUESTED and not m.confidential and has_perm(
        actor, perms.HANDLE, entity_id=m.entity_id, unit_id=m.unit_id)
    _require(manages(actor, m) or self_take, perms.MANAGE)
    if owner_id not in _members(m.entity_id):
        raise ValidationError({"owner_id": [_("Choose a member of the entity.")]})
    if not has_perm(entity_members(m.entity_id).get(pk=owner_id), perms.HANDLE, entity_id=m.entity_id,
                    unit_id=m.unit_id):
        raise ValidationError({"owner_id": [_("This person does not handle legal matters.")]})
    was = m.status
    m.owner_id, m.status = owner_id, S.OPEN
    m.opened_at = m.opened_at or timezone.now()
    m.next_review_on = m.next_review_on or _review_on(m)
    save(m, actor, ["owner", "status", "opened_at", "next_review_on"])
    note(m, actor, _("Assigned to %(name)s.") % {"name": m.owner.get_full_name() or m.owner.username},
         internal=False)
    log(m, actor, "legal.assigned", owner_id=owner_id, previous_status=was)
    if owner_id != actor.pk:
        events.emit(events.ASSIGNED, **events.payload(m, actor, recipient_ids=[owner_id],
                                                      title=_("Legal matter %(n)s assigned to you") % {"n": m.number}))
    return m


UPDATABLE = ("title", "description", "unit_id", "jurisdiction_id", "court_reference", "our_role", "claimed_amount",
             "risk", "provision_amount", "confidential", "advice", "next_review_on")


@transaction.atomic
def update_matter(*, actor, matter: Matter, changes: dict) -> Matter:
    """F02/F08 — edit; risk and provision changes are journaled and emitted (RG04)."""
    m = _locked(matter)
    _active(m)
    _require(handles(actor, m), perms.HANDLE)
    unknown = set(changes) - set(UPDATABLE)
    if unknown:
        raise ValidationError({sorted(unknown)[0]: [_("This field cannot be changed.")]})
    if "confidential" in changes and not (manages(actor, m) or m.owner_id == actor.pk):
        raise PermissionDenied(perms.MANAGE)
    before = {f: getattr(m, f) for f in ("claimed_amount", "risk", "provision_amount")}
    fields: list[str] = []
    for key, value in changes.items():
        if key in MONEY_FIELDS:
            value = money(value, key)
        elif key == "unit_id":
            m.unit = _unit(m.entity_id, value)
            fields.append("unit")
            continue
        elif key == "jurisdiction_id":
            m.jurisdiction = _jurisdiction(m.entity_id, value)
            fields.append("jurisdiction")
            continue
        elif key == "title":
            value = required(value, "title", _("Give a title."))
        elif key == "our_role" and value not in Matter.Role.values:
            raise ValidationError({"our_role": [_("Unknown role.")]})
        elif key == "confidential":
            value = bool(value) and value not in ("false", "0")
        elif key == "next_review_on":
            value = dt.date.fromisoformat(value) if isinstance(value, str) and value else (value or None)
        elif isinstance(value, str):
            value = value.strip()
        setattr(m, key, value)
        fields.append(key)
    _check_risk(m.entity_id, m.risk, m.provision_amount)
    if "risk" in changes and "next_review_on" not in changes:   # F08 — reassessing the risk is the review
        m.next_review_on = _review_on(m)
        fields.append("next_review_on")
    if fields:
        save(m, actor, fields)
    changed = {f: (str(before[f]), str(getattr(m, f))) for f in before if before[f] != getattr(m, f)}
    if changed:
        note(m, actor, "; ".join(f"{f}: {a} → {b}" for f, (a, b) in changed.items()))
        if {"risk", "provision_amount"} & set(changed):
            events.emit(events.PROVISION_CHANGED, **events.payload(
                m, actor, risk=m.risk, provision=str(m.provision_amount), previous=str(before["provision_amount"]),
                currency=m.currency))
    log(m, actor, "legal.updated", fields=sorted(fields), changed=changed)
    return m


@transaction.atomic
def set_members(*, actor, matter: Matter, user_ids: list[int]) -> Matter:
    """F04 — the team (access to a confidential matter, RG02)."""
    m = _locked(matter)
    _active(m)
    _require(manages(actor, m) or m.owner_id == actor.pk, perms.MANAGE)
    allowed = _members(m.entity_id)
    ids = {int(u) for u in user_ids}
    if ids - allowed:
        raise ValidationError({"user_ids": [_("Choose members of the entity.")]})
    m.members.set(ids)
    log(m, actor, "legal.members", user_ids=sorted(ids))
    return m


@transaction.atomic
def add_party(*, actor, matter: Matter, contact_id, role: str, note_text: str = "") -> MatterParty:
    """F04."""
    from modules.contacts.models import Contact
    m = _locked(matter)
    _active(m)
    _require(handles(actor, m), perms.HANDLE)
    if role not in MatterParty.Role.values:
        raise ValidationError({"role": [_("Unknown role.")]})
    contact = Contact.objects.filter(pk=contact_id, entity_id=m.entity_id).first()
    if contact is None:
        raise ValidationError({"contact_id": [_("Choose a contact of the entity.")]})
    if MatterParty.objects.filter(matter=m, contact=contact, role=role).exists():
        raise ValidationError({"contact_id": [_("This party is already listed with this role.")]})
    p = MatterParty.objects.create(entity_id=m.entity_id, matter=m, contact=contact, role=role,
                                   note=note_text.strip()[:200], created_by=actor)
    log(m, actor, "legal.party_added", contact=contact.name, role=role)
    return p


@transaction.atomic
def remove_party(*, actor, party: MatterParty) -> None:
    m = _locked(party.matter)
    _active(m)
    _require(handles(actor, m), perms.HANDLE)
    log(m, actor, "legal.party_removed", contact=party.contact.name, role=party.role)
    party.delete()


@transaction.atomic
def add_note(*, actor, matter: Matter, text: str, internal: bool = True) -> MatterNote:
    """F09."""
    m = _locked(matter)
    _active(m)
    _require(handles(actor, m), perms.HANDLE)
    return note(m, actor, required(text, "text", _("Write the note.")), internal=internal, automatic=False)


@transaction.atomic
def suspend_matter(*, actor, matter: Matter, reason: str) -> Matter:
    m = _locked(matter)
    if m.status != S.OPEN:
        raise InvalidTransition(m.status, S.SUSPENDED)
    _require(handles(actor, m), perms.HANDLE)
    m.status, m.status_reason = S.SUSPENDED, required(reason, "reason", _("Give the reason."))
    save(m, actor, ["status", "status_reason"])
    note(m, actor, _("Suspended: %(r)s") % {"r": m.status_reason}, internal=False)
    log(m, actor, "legal.suspended", reason=m.status_reason)
    return m


@transaction.atomic
def resume_matter(*, actor, matter: Matter) -> Matter:
    m = _locked(matter)
    if m.status != S.SUSPENDED:
        raise InvalidTransition(m.status, S.OPEN)
    _require(handles(actor, m), perms.HANDLE)
    m.status = S.OPEN
    save(m, actor, ["status"])
    note(m, actor, _("Resumed."), internal=False)
    log(m, actor, "legal.resumed")
    return m


@transaction.atomic
def close_matter(*, actor, matter: Matter, outcome: str, summary: str = "", outcome_amount=None,
                 advice: str | None = None) -> Matter:
    """A05/B08 — F10, RG06, RG07; the provision is reversed."""
    m = _locked(matter)
    _active(m, S.CLOSED)
    _require(handles(actor, m), perms.HANDLE)
    if outcome not in Matter.Outcome.values:
        raise ValidationError({"outcome": [_("Choose the outcome.")]})
    if advice is not None:
        m.advice = advice.strip()
    if m.kind == Kind.ADVICE and not m.advice:
        raise ValidationError({"advice": [_("Write the advice before closing.")]})
    now = timezone.now()
    if m.hearings.filter(status=Hearing.Status.SCHEDULED, starts_at__gt=now).exists():
        raise ValidationError({"outcome": [_("A hearing is still scheduled: hold, postpone or cancel it first.")]})
    open_deadlines = m.deadlines.filter(status=Deadline.Status.OPEN)
    if open_deadlines.exists():
        if not conf.drop_open_deadlines(m.entity_id):
            raise ValidationError({"outcome": [_("Deadlines are still open: complete or drop them first.")]})
        open_deadlines.update(status=Deadline.Status.DROPPED, reason=_("Matter closed"))
    previous = m.provision_amount
    m.outcome, m.summary = outcome, summary.strip()
    m.outcome_amount = money(outcome_amount, "outcome_amount") if outcome_amount not in (None, "") else None
    m.provision_amount, m.status, m.closed_at, m.next_review_on = Decimal("0"), S.CLOSED, now, None
    save(m, actor, ["advice", "outcome", "summary", "outcome_amount", "provision_amount", "status", "closed_at",
                    "next_review_on"])
    note(m, actor, _("Closed: %(o)s.") % {"o": m.get_outcome_display()}, internal=False)
    log(m, actor, "legal.closed", outcome=outcome)
    if previous:
        events.emit(events.PROVISION_CHANGED, **events.payload(m, actor, risk=m.risk, provision="0.00",
                                                               previous=str(previous), currency=m.currency))
    recipients = [m.requester_id] if m.requester_id and m.requester_id != actor.pk else []
    events.emit(events.CLOSED, **events.payload(m, actor, outcome=outcome, recipient_ids=recipients,
                                                title=_("Your legal request %(n)s has an answer") % {"n": m.number}))
    return m


@transaction.atomic
def reopen_matter(*, actor, matter: Matter, reason: str) -> Matter:
    m = _locked(matter)
    if m.status != S.CLOSED:
        raise InvalidTransition(m.status, S.OPEN)
    _require(manages(actor, m), perms.MANAGE)
    m.status_reason = required(reason, "reason", _("Give the reason."))
    m.status, m.closed_at, m.outcome = S.OPEN, None, ""
    m.next_review_on = _review_on(m)
    save(m, actor, ["status", "status_reason", "closed_at", "outcome", "next_review_on"])
    note(m, actor, _("Reopened: %(r)s") % {"r": m.status_reason}, internal=False)
    log(m, actor, "legal.reopened", reason=m.status_reason)
    events.emit(events.REOPENED, **events.payload(m, actor))
    return m


@transaction.atomic
def cancel_matter(*, actor, matter: Matter, reason: str) -> Matter:
    m = _locked(matter)
    if m.status not in (S.REQUESTED, S.OPEN):
        raise InvalidTransition(m.status, S.CANCELLED)
    _require(manages(actor, m), perms.MANAGE)
    m.status_reason = required(reason, "reason", _("Give the reason."))
    m.status, m.next_review_on = S.CANCELLED, None
    save(m, actor, ["status", "status_reason", "next_review_on"])
    m.deadlines.filter(status=Deadline.Status.OPEN).update(status=Deadline.Status.DROPPED, reason=m.status_reason)
    m.hearings.filter(status=Hearing.Status.SCHEDULED).update(status=Hearing.Status.CANCELLED, reason=m.status_reason)
    note(m, actor, _("Cancelled: %(r)s") % {"r": m.status_reason}, internal=False)
    log(m, actor, "legal.cancelled", reason=m.status_reason)
    return m
