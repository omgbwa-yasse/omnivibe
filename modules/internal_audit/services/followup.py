"""Responses, action plans, verification and daily reminders (F08, F11, F12)."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied, entity_members

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import Audit, AuditAction, Finding
from ..selectors import audits, is_auditee, manages
from ._common import log, required, save
from .audits import note

S = Audit.Status
A = AuditAction.Status


@transaction.atomic
def respond(*, actor, finding: Finding, agreed: bool, response: str = "") -> Finding:
    """A09–A11 — the auditee agrees, or accepts the risk with a reason."""
    f = Finding.objects.select_for_update().select_related("audit").get(pk=finding.pk)
    a = f.audit
    if not (is_auditee(actor, a) or manages(actor, a)):
        raise PermissionDenied(perms.MANAGE)
    if a.status != S.REPORTING:
        raise InvalidTransition(a.status, a.status)
    response = (response or "").strip()
    if not agreed and not response:
        raise ValidationError({"response": [_("Explain why the risk is accepted.")]})
    f.agreed, f.response, f.response_by, f.response_at = bool(agreed), response, actor, timezone.now()
    save(f, actor, ["agreed", "response", "response_by", "response_at"])
    note(a, actor, (_("%(r)s: agreed.") if agreed else _("%(r)s: risk accepted by management.")) % {"r": f.ref})
    log(a, actor, "internal_audit.responded", ref=f.ref, agreed=bool(agreed))
    return f


@transaction.atomic
def add_action(*, actor, finding: Finding, description: str, owner_id: int, due_on: dt.date) -> AuditAction:
    """A10 — F11."""
    f = Finding.objects.select_related("audit").get(pk=finding.pk)
    a = f.audit
    if not (is_auditee(actor, a) or audits(actor, a)):
        raise PermissionDenied(perms.AUDIT)
    if a.status not in (S.REPORTING, S.ISSUED):
        raise InvalidTransition(a.status, a.status)
    if f.agreed is False:
        raise ValidationError({"finding": [_("The risk of this finding was accepted: no action is expected.")]})
    if not owner_id or not entity_members(a.entity_id).filter(pk=owner_id).exists():
        raise ValidationError({"owner_id": [_("Choose a member of the entity.")]})
    if due_on is None:
        raise ValidationError({"due_on": [_("Give the due date.")]})
    if due_on < timezone.localdate():
        raise ValidationError({"due_on": [_("The date is in the past.")]})
    x = AuditAction.objects.create(entity_id=a.entity_id, finding=f, owner_id=owner_id, due_on=due_on,
                                   description=required(description, "description", _("Describe the action.")),
                                   created_by=actor, updated_by=actor)
    note(a, actor, _("Action on %(r)s due %(d)s.") % {"r": f.ref, "d": due_on.strftime("%d/%m/%Y")})
    log(a, actor, "internal_audit.action_added", ref=f.ref)
    return x


def _action(x: AuditAction) -> AuditAction:
    return AuditAction.objects.select_for_update().select_related("finding__audit").get(pk=x.pk)


@transaction.atomic
def implement_action(*, actor, action: AuditAction, evidence: str) -> AuditAction:
    """B02 — the owner declares the action done, with evidence."""
    x = _action(action)
    a = x.finding.audit
    if x.owner_id != actor.pk and not manages(actor, a):
        raise PermissionDenied(perms.MANAGE)
    if x.status != A.OPEN or a.status not in (S.REPORTING, S.ISSUED):
        raise InvalidTransition(x.status, A.IMPLEMENTED)
    x.status, x.implemented_on = A.IMPLEMENTED, timezone.localdate()
    x.evidence = required(evidence, "evidence", _("Describe what was done."))
    save(x, actor, ["status", "implemented_on", "evidence"])
    note(a, actor, _("Action on %(r)s implemented.") % {"r": x.finding.ref})
    log(a, actor, "internal_audit.action_implemented", ref=x.finding.ref)
    if conf.verification_required(a.entity_id) and a.lead_id != actor.pk:
        events.emit(events.ACTION_IMPLEMENTED, **events.payload(a, actor, recipient_ids=[a.lead_id], title=_(
            "Action on %(n)s %(r)s to verify") % {"n": a.number, "r": x.finding.ref}))
    return x


@transaction.atomic
def verify_action(*, actor, action: AuditAction, accepted: bool, note_text: str = "") -> AuditAction:
    """B03 — the auditor verifies, or sends the action back with a reason."""
    x = _action(action)
    a = x.finding.audit
    if not audits(actor, a):
        raise PermissionDenied(perms.AUDIT)
    if x.status != A.IMPLEMENTED:
        raise InvalidTransition(x.status, A.VERIFIED)
    note_text = (note_text or "").strip()
    if accepted:
        x.status, x.verified_by, x.verified_on = A.VERIFIED, actor, timezone.localdate()
    else:
        if not note_text:
            raise ValidationError({"note": [_("Give the reason.")]})
        x.status, x.implemented_on = A.OPEN, None
    x.review_note = note_text
    save(x, actor, ["status", "verified_by", "verified_on", "implemented_on", "review_note"])
    note(a, actor, (_("Action on %(r)s verified.") if accepted else _("Action on %(r)s reopened: %(m)s")) % {
        "r": x.finding.ref, "m": note_text})
    log(a, actor, "internal_audit.action_verified", ref=x.finding.ref, accepted=bool(accepted))
    return x


def daily(today: dt.date | None = None) -> dict[str, int]:
    """F12 — once a day: reminders P04 days before, overdue actions, late responses. Never twice a day."""
    today = today or timezone.localdate()
    out = {"reminders": 0, "overdue": 0, "responses": 0}
    open_actions = AuditAction.objects.filter(status=A.OPEN, finding__audit__status__in=(S.REPORTING, S.ISSUED)) \
        .exclude(last_reminder=today).select_related("finding__audit")
    for x in open_actions:
        a = x.finding.audit
        left = (x.due_on - today).days
        if left < 0:
            event, recipients, key = events.ACTION_OVERDUE, sorted({x.owner_id, a.lead_id}), "overdue"
            title = _("Audit action overdue (%(n)s %(r)s)") % {"n": a.number, "r": x.finding.ref}
        elif left in conf.reminder_days(a.entity_id):
            event, recipients, key = events.ACTION_REMINDER, [x.owner_id], "reminders"
            title = _("Audit action due in %(k)s day(s) (%(n)s %(r)s)") % {"k": left, "n": a.number,
                                                                          "r": x.finding.ref}
        else:
            continue
        with transaction.atomic():
            AuditAction.objects.filter(pk=x.pk).update(last_reminder=today)
            events.emit(event, **events.payload(a, None, recipient_ids=recipients, title=title, action_id=str(x.id)))
        out[key] += 1
    late = Audit.objects.filter(status=S.REPORTING, response_due_on__lt=today).exclude(last_reminder=today)
    for a in late:
        if not a.findings.filter(severity__in=Finding.RATED, agreed__isnull=True).exists():
            continue
        with transaction.atomic():
            Audit.objects.filter(pk=a.pk).update(last_reminder=today)
            events.emit(events.RESPONSE_OVERDUE, **events.payload(
                a, None, recipient_ids=sorted({x for x in (a.auditee_id, a.lead_id) if x}),
                title=_("Responses to audit report %(n)s are overdue") % {"n": a.number}))
        out["responses"] += 1
    return out
