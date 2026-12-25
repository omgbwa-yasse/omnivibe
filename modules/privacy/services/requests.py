"""F05–F08, F12 — requests of data subjects."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import ensure_enabled
from omni.core.errors import InvalidTransition
from omni.core.models import Entity
from omni.core.permissions import PermissionDenied, ensure_perm, entity_members, has_perm

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import PrivacyNote, Processing, SubjectRequest
from ..selectors import is_dpo
from ._common import log, required, save
from .registry import add_months

R = SubjectRequest.Status
K = SubjectRequest.Kind


def note(r: SubjectRequest, actor, text: str, *, automatic: bool = True) -> PrivacyNote:
    author = actor if getattr(actor, "is_authenticated", False) else None
    return PrivacyNote.objects.create(entity_id=r.entity_id, request=r, author=author, at=timezone.now(), text=text,
                                      automatic=automatic, created_by=author)


def _link(r) -> str:
    return f"/privacy/requests/{r.id}"


def _dpos(entity_id: int) -> list[int]:
    return [u.pk for u in entity_members(entity_id) if has_perm(u, perms.MANAGE, entity_id=entity_id)]


def _processings(entity_id: int, ids) -> list[Processing]:
    ids = [i for i in (ids or []) if str(i).strip()]
    out = list(Processing.objects.filter(entity_id=entity_id, pk__in=ids))
    if len(out) != len(set(map(str, ids))):
        raise ValidationError({"processing_ids": [_("Unknown processing.")]})
    return out


@transaction.atomic
def create_request(*, actor, entity_id: int, kind: str, requester_name: str, requester_contact: str = "",
                   channel: str = "", description: str = "", received_on: dt.date | None = None,
                   processing_ids=()) -> SubjectRequest:
    """A01 — F05; RG01, RG06."""
    from omni.core.sequences import next_number
    ensure_enabled("privacy", entity_id)
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    if kind not in K.values:
        raise ValidationError({"kind": [_("Choose the type of request.")]})
    today = timezone.localdate()
    received_on = received_on or today
    if received_on > today:
        raise ValidationError({"received_on": [_("The date cannot be in the future.")]})
    entity = Entity.objects.get(pk=entity_id)
    r = SubjectRequest.objects.create(
        entity=entity, number=next_number(name="privacy_request", pattern=conf.get(entity_id, conf.REQUEST_PATTERN),
                                          entity=entity, on=received_on),
        kind=kind, requester_name=required(requester_name, "requester_name", _("Give the requester's name."))[:200],
        requester_contact=requester_contact.strip()[:200], channel=channel.strip()[:40],
        description=description.strip(), received_on=received_on,
        due_on=received_on + dt.timedelta(days=conf.response_days(entity_id)), created_by=actor, updated_by=actor)
    r.processings.set(_processings(entity_id, processing_ids))
    note(r, actor, _("Request received; answer due by %(d)s.") % {"d": r.due_on.strftime("%d/%m/%Y")})
    log(r, actor, "privacy.request_created", kind=kind)
    events.emit(events.REQUEST_RECEIVED, **events.payload(r, actor, _link(r), kind=kind))
    return r


def _lock(r: SubjectRequest) -> SubjectRequest:
    return SubjectRequest.objects.select_for_update().get(pk=r.pk)


def _works(actor, r: SubjectRequest) -> None:
    if not (is_dpo(actor, r.entity_id) or r.handler_id == actor.pk):
        raise PermissionDenied(perms.HANDLE)
    if r.status not in SubjectRequest.OPEN:
        raise InvalidTransition(r.status, r.status)


@transaction.atomic
def update_request(*, actor, request: SubjectRequest, **fields) -> SubjectRequest:
    r = _lock(request)
    _works(actor, r)
    changed = []
    for k in ("requester_name", "requester_contact", "channel", "description"):
        if k in fields and getattr(r, k) != (fields[k] or "").strip():
            setattr(r, k, (fields[k] or "").strip())
            changed.append(k)
    if "processing_ids" in fields:
        r.processings.set(_processings(r.entity_id, fields["processing_ids"]))
    if not r.requester_name:
        raise ValidationError({"requester_name": [_("Give the requester's name.")]})
    if changed:
        save(r, actor, changed)
        log(r, actor, "privacy.request_updated", fields=changed)
    return r


@transaction.atomic
def assign_request(*, actor, request: SubjectRequest, handler_id: int) -> SubjectRequest:
    """A02 — RG09."""
    r = _lock(request)
    if not is_dpo(actor, r.entity_id):
        raise PermissionDenied(perms.MANAGE)
    if r.status not in SubjectRequest.OPEN:
        raise InvalidTransition(r.status, r.status)
    user = entity_members(r.entity_id).filter(pk=handler_id).first() if handler_id else None
    if user is None or not (has_perm(user, perms.HANDLE, entity_id=r.entity_id) or is_dpo(user, r.entity_id)):
        raise ValidationError({"handler_id": [_("Choose a person allowed to handle requests.")]})
    r.handler, r.status = user, R.IN_PROGRESS
    save(r, actor, ["handler", "status"])
    note(r, actor, _("Assigned to %(n)s.") % {"n": user.get_full_name() or user.username})
    log(r, actor, "privacy.request_assigned", handler=user.pk)
    if user.pk != actor.pk:
        events.emit(events.REQUEST_ASSIGNED, **events.payload(r, actor, _link(r), recipient_ids=[user.pk], title=_(
            "Data subject request %(n)s assigned to you (due %(d)s)") % {
            "n": r.number, "d": r.due_on.strftime("%d/%m/%Y")}))
    return r


@transaction.atomic
def verify_identity(*, actor, request: SubjectRequest, method: str) -> SubjectRequest:
    """A03 — RG07: records who checked, when and how; never a copy of the document."""
    r = _lock(request)
    _works(actor, r)
    r.identity_method = required(method, "method", _("Say how the identity was checked."))[:200]
    r.identity_verified_at, r.identity_verified_by = timezone.now(), actor
    r.status = R.IN_PROGRESS
    save(r, actor, ["identity_method", "identity_verified_at", "identity_verified_by", "status"])
    note(r, actor, _("Identity verified (%(m)s).") % {"m": r.identity_method})
    log(r, actor, "privacy.identity_verified")
    return r


@transaction.atomic
def extend_request(*, actor, request: SubjectRequest, days: int, reason: str) -> SubjectRequest:
    """A05 — RG06: once, at most P04 days, before the initial due date."""
    r = _lock(request)
    _works(actor, r)
    if r.extended_on:
        raise ValidationError({"days": [_("The deadline has already been extended.")]})
    if timezone.localdate() > r.due_on:
        raise ValidationError({"days": [_("The deadline has passed: it can no longer be extended.")]})
    try:
        days = int(days)
    except (TypeError, ValueError):
        raise ValidationError({"days": [_("Enter a whole number.")]}) from None
    limit = conf.extension_days(r.entity_id)
    if not 1 <= days <= limit:
        raise ValidationError({"days": [_("Between 1 and %(n)s days.") % {"n": limit}]})
    r.extension_reason = required(reason, "reason", _("Give the reason, it must be told to the requester."))
    r.due_on, r.extended_on = r.due_on + dt.timedelta(days=days), timezone.localdate()
    save(r, actor, ["extension_reason", "due_on", "extended_on"])
    note(r, actor, _("Deadline extended to %(d)s: %(r)s") % {"d": r.due_on.strftime("%d/%m/%Y"),
                                                             "r": r.extension_reason})
    log(r, actor, "privacy.request_extended", days=days)
    return r


@transaction.atomic
def answer_request(*, actor, request: SubjectRequest, response: str) -> SubjectRequest:
    """A06 — RG07."""
    r = _lock(request)
    _works(actor, r)
    if r.kind not in SubjectRequest.NO_IDENTITY and not r.identity_verified_at:
        raise ValidationError({"identity": [_("Verify the requester's identity before answering.")]})
    r.response = required(response, "response", _("Write the answer sent to the requester."))
    r.status, r.answered_on = R.ANSWERED, timezone.localdate()
    save(r, actor, ["response", "status", "answered_on"])
    note(r, actor, _("Answered."))
    log(r, actor, "privacy.request_answered", on_time=r.answered_on <= r.due_on)
    events.emit(events.REQUEST_ANSWERED, **events.payload(r, actor, _link(r), on_time=r.answered_on <= r.due_on))
    return r


@transaction.atomic
def reject_request(*, actor, request: SubjectRequest, reason: str) -> SubjectRequest:
    """A07 — RG08 (manifestly unfounded or excessive, identity not established, legal exception…)."""
    r = _lock(request)
    _works(actor, r)
    r.rejection_reason = required(reason, "reason", _("Give the reason, it must be told to the requester."))
    r.status, r.answered_on = R.REJECTED, timezone.localdate()
    save(r, actor, ["rejection_reason", "status", "answered_on"])
    note(r, actor, _("Rejected: %(r)s") % {"r": r.rejection_reason})
    log(r, actor, "privacy.request_rejected")
    events.emit(events.REQUEST_ANSWERED, **events.payload(r, actor, _link(r), on_time=r.answered_on <= r.due_on))
    return r


@transaction.atomic
def close_request(*, actor, request: SubjectRequest) -> SubjectRequest:
    r = _lock(request)
    if not (is_dpo(actor, r.entity_id) or r.handler_id == actor.pk):
        raise PermissionDenied(perms.HANDLE)
    if r.status not in (R.ANSWERED, R.REJECTED):
        raise InvalidTransition(r.status, R.CLOSED)
    r.status, r.closed_on = R.CLOSED, timezone.localdate()
    save(r, actor, ["status", "closed_on"])
    note(r, actor, _("Closed."))
    log(r, actor, "privacy.request_closed")
    return r


@transaction.atomic
def add_note(*, actor, request: SubjectRequest, text: str) -> PrivacyNote:
    _works(actor, request)
    return note(request, actor, required(text, "text", _("Write the note.")), automatic=False)


def purge(today: dt.date | None = None) -> int:
    """F12 — RG14: requester identity erased P09 months after closing; the trace stays."""
    today = today or timezone.localdate()
    n = 0
    for r in SubjectRequest.objects.filter(status=R.CLOSED, purged=False, closed_on__isnull=False):
        if add_months(r.closed_on, conf.retention_months(r.entity_id)) > today:
            continue
        with transaction.atomic():
            SubjectRequest.objects.filter(pk=r.pk).update(
                requester_name="", requester_contact="", description="", response="", purged=True)
            PrivacyNote.objects.filter(request=r, automatic=False).update(text="—")
            log(r, None, "privacy.request_purged")
        n += 1
    return n
