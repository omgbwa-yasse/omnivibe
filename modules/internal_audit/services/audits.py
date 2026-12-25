"""Engagements (F03, F04, F05, F08, F09, F10). Transitions in docs/05-etats.md."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import ensure_enabled
from omni.core.errors import InvalidTransition
from omni.core.models import Assignment, Entity, Unit
from omni.core.permissions import PermissionDenied, ensure_perm, entity_members

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import Audit, AuditableArea, AuditAction, AuditNote, AuditPlan, AuditType, ChecklistItem, Finding
from ..selectors import audits, is_auditee, is_lead, manages
from ._common import log, required, save

S = Audit.Status
EDITABLE = ("title", "objectives", "scope", "criteria", "planned_start", "planned_end", "auditee_id")


def note(a: Audit, actor, text: str, *, automatic: bool = True) -> AuditNote:
    """F10 — journal entry; every transition writes one."""
    author = actor if getattr(actor, "is_authenticated", False) else None
    return AuditNote.objects.create(entity_id=a.entity_id, audit=a, author=author, at=timezone.now(), text=text,
                                    automatic=automatic, created_by=author)


def _lock(a: Audit) -> Audit:
    return Audit.objects.select_for_update().get(pk=a.pk)


def _transition(a: Audit, allowed: tuple, target: str) -> None:
    if a.status not in allowed:
        raise InvalidTransition(a.status, target)


def _members(entity_id: int) -> set[int]:
    return set(entity_members(entity_id).values_list("pk", flat=True))


def _units_of(user_ids, entity_id: int) -> dict[int, set[int]]:
    today = timezone.localdate()
    out: dict[int, set[int]] = {}
    for uid, unit_id in Assignment.objects.filter(
            user_id__in=user_ids, position__unit__entity_id=entity_id, starts_on__lte=today).filter(
            Q(ends_on__isnull=True) | Q(ends_on__gte=today)).values_list("user_id", "position__unit_id"):
        out.setdefault(uid, set()).add(unit_id)
    return out


def _check_team(entity_id: int, unit_id, lead_id: int, team_ids: set[int], auditee_id) -> None:
    """RG02 independence, RG03 the auditee is not an auditor."""
    members = _members(entity_id)
    everyone = {lead_id, *team_ids}
    if not everyone <= members:
        raise ValidationError({"team_ids": [_("Choose members of the entity.")]})
    if auditee_id and auditee_id in everyone:
        raise ValidationError({"auditee_id": [_("The auditee cannot be part of the audit team.")]})
    if unit_id and conf.block_own_unit(entity_id):
        units = _units_of(everyone, entity_id)
        own = [uid for uid in everyone if unit_id in units.get(uid, set())]
        if own:
            raise ValidationError({"team_ids": [_("Independence: an auditor cannot audit their own unit.")]})


def _dates(start, end) -> None:
    if start and end and end < start:
        raise ValidationError({"planned_end": [_("The end must follow the start.")]})


def next_number_for(entity: Entity, atype: AuditType) -> str:
    from omni.core.sequences import next_number
    return next_number(name="audit", pattern=conf.pattern(entity.id), entity=entity, on=timezone.localdate(),
                       type_code=atype.prefix)


@transaction.atomic
def create_audit(*, actor, entity_id: int, type_id, title: str, lead_id: int, team_ids=(), area_id=None,
                 unit_id=None, auditee_id=None, plan_id=None, objectives: str = "", scope: str = "",
                 criteria: str = "", planned_start: dt.date | None = None,
                 planned_end: dt.date | None = None) -> Audit:
    """A03 — F03, F04; RG01–RG04, RG10."""
    ensure_enabled("internal_audit", entity_id)
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    atype = AuditType.objects.filter(pk=type_id, entity_id=entity_id, is_active=True).first()
    if atype is None:
        raise ValidationError({"type_id": [_("Choose an active audit type.")]})
    area = AuditableArea.objects.filter(pk=area_id, entity_id=entity_id, is_active=True).first() if area_id else None
    if area_id and area is None:
        raise ValidationError({"area_id": [_("Choose an active auditable area.")]})
    unit_id = unit_id or (area.unit_id if area else None)
    if unit_id and not Unit.objects.filter(pk=unit_id, entity_id=entity_id).exists():
        raise ValidationError({"unit_id": [_("Unknown unit.")]})
    auditee_id = auditee_id or (area.owner_id if area else None)
    if auditee_id and auditee_id not in _members(entity_id):
        raise ValidationError({"auditee_id": [_("Choose a member of the entity.")]})
    plan = AuditPlan.objects.filter(pk=plan_id, entity_id=entity_id).first() if plan_id else None
    if plan_id and plan is None:
        raise ValidationError({"plan_id": [_("Unknown plan.")]})
    if not lead_id:
        raise ValidationError({"lead_id": [_("Choose the lead auditor.")]})
    team = {int(x) for x in team_ids if x} - {int(lead_id)}
    _check_team(entity_id, unit_id, int(lead_id), team, auditee_id)
    _dates(planned_start, planned_end)
    entity = Entity.objects.get(pk=entity_id)
    a = Audit.objects.create(
        entity=entity, number=next_number_for(entity, atype), plan=plan, type=atype, area=area, unit_id=unit_id,
        title=required(title, "title", _("Give a title.")), objectives=objectives.strip(), scope=scope.strip(),
        criteria=criteria.strip(), lead_id=lead_id, auditee_id=auditee_id, planned_start=planned_start,
        planned_end=planned_end, created_by=actor, updated_by=actor)
    a.team.set(team)
    note(a, actor, _("Audit planned."))
    if plan:
        note(a, actor, _("Added to the %(y)s plan.") % {"y": plan.year})
    log(a, actor, "internal_audit.created", type=atype.code)
    recipients = sorted({int(lead_id), *team, *([auditee_id] if auditee_id else [])} - {actor.pk})
    when = planned_start.strftime("%d/%m/%Y") if planned_start else "—"
    events.emit(events.PLANNED, **events.payload(a, actor, recipient_ids=recipients, title=_(
        "Audit %(n)s planned (start %(d)s)") % {"n": a.number, "d": when}))
    return a


@transaction.atomic
def update_audit(*, actor, audit: Audit, **fields) -> Audit:
    """Scoping fields until the draft report."""
    a = _lock(audit)
    if not manages(actor, a):
        raise PermissionDenied(perms.MANAGE)
    _transition(a, (S.PLANNED, S.FIELDWORK), a.status)
    changed = []
    for k, v in fields.items():
        if k not in EDITABLE:
            continue
        if k == "title":
            v = required(v, "title", _("Give a title."))
        elif k == "auditee_id":
            v = v or None
            if v and v not in _members(a.entity_id):
                raise ValidationError({"auditee_id": [_("Choose a member of the entity.")]})
            if v and (v == a.lead_id or a.team.filter(pk=v).exists()):
                raise ValidationError({"auditee_id": [_("The auditee cannot be part of the audit team.")]})
        elif isinstance(v, str):
            v = v.strip()
        if getattr(a, k) != v:
            setattr(a, k, v)
            changed.append(k)
    _dates(a.planned_start, a.planned_end)
    if changed:
        save(a, actor, changed)
        log(a, actor, "internal_audit.updated", fields=changed)
    return a


@transaction.atomic
def set_team(*, actor, audit: Audit, lead_id: int, team_ids=()) -> Audit:
    """F04 — RG02, RG03."""
    a = _lock(audit)
    if not manages(actor, a):
        raise PermissionDenied(perms.MANAGE)
    _transition(a, (S.PLANNED, S.FIELDWORK), a.status)
    team = {int(x) for x in team_ids if x} - {int(lead_id)}
    _check_team(a.entity_id, a.unit_id, int(lead_id), team, a.auditee_id)
    a.lead_id = int(lead_id)
    save(a, actor, ["lead"])
    a.team.set(team)
    note(a, actor, _("Audit team updated."))
    log(a, actor, "internal_audit.team", lead=a.lead_id, team=sorted(team))
    return a


@transaction.atomic
def start_audit(*, actor, audit: Audit) -> Audit:
    """A05 — F05: the template work programme of the type is copied."""
    a = _lock(audit)
    if not audits(actor, a):
        raise PermissionDenied(perms.AUDIT)
    _transition(a, (S.PLANNED,), S.FIELDWORK)
    a.status, a.started_on = S.FIELDWORK, timezone.localdate()
    save(a, actor, ["status", "started_on"])
    ChecklistItem.objects.bulk_create([
        ChecklistItem(entity_id=a.entity_id, audit=a, order=n, question=q, created_by=actor, updated_by=actor)
        for n, q in enumerate(a.type.checklist or [], start=1)])
    note(a, actor, _("Fieldwork started."))
    log(a, actor, "internal_audit.started")
    events.emit(events.STARTED, **events.payload(a, actor))
    return a


@transaction.atomic
def set_opinion(*, actor, audit: Audit, opinion: str, conclusion: str = "") -> Audit:
    a = _lock(audit)
    if not audits(actor, a):
        raise PermissionDenied(perms.AUDIT)
    _transition(a, (S.FIELDWORK, S.REPORTING), a.status)
    if opinion not in Audit.Opinion.values:
        raise ValidationError({"opinion": [_("Choose the opinion.")]})
    a.opinion, a.conclusion = opinion, (conclusion or "").strip()
    save(a, actor, ["opinion", "conclusion"])
    log(a, actor, "internal_audit.opinion", opinion=opinion)
    return a


@transaction.atomic
def draft_report(*, actor, audit: Audit) -> Audit:
    """A08 — F08; RG05, RG12."""
    a = _lock(audit)
    if not is_lead(actor, a):
        raise PermissionDenied(perms.AUDIT)
    _transition(a, (S.FIELDWORK,), S.REPORTING)
    pending = a.checks.filter(result=ChecklistItem.Result.PENDING).count()
    if pending:
        raise ValidationError({"checks": [_("%(n)s test(s) of the work programme are still to do.") % {"n": pending}]})
    if not a.opinion:
        raise ValidationError({"opinion": [_("Give the overall opinion first.")]})
    today = timezone.localdate()
    a.status, a.drafted_on = S.REPORTING, today
    a.response_due_on = today + dt.timedelta(days=conf.response_days(a.entity_id))
    save(a, actor, ["status", "drafted_on", "response_due_on"])
    note(a, actor, _("Draft report sent; responses expected by %(d)s.") % {
        "d": a.response_due_on.strftime("%d/%m/%Y")})
    log(a, actor, "internal_audit.drafted")
    if a.auditee_id:
        events.emit(events.DRAFTED, **events.payload(a, actor, recipient_ids=[a.auditee_id], title=_(
            "Draft audit report %(n)s: your responses are expected by %(d)s") % {
            "n": a.number, "d": a.response_due_on.strftime("%d/%m/%Y")}))
    return a


@transaction.atomic
def issue_report(*, actor, audit: Audit) -> Audit:
    """A12 — F08; RG07, RG08."""
    a = _lock(audit)
    if not manages(actor, a):
        raise PermissionDenied(perms.MANAGE)
    _transition(a, (S.REPORTING,), S.ISSUED)
    rated = a.findings.filter(severity__in=Finding.RATED)
    if conf.require_responses(a.entity_id):
        missing = list(rated.filter(agreed__isnull=True).values_list("ref", flat=True))
        if missing:
            raise ValidationError({"findings": [_("No response yet for: %(r)s.") % {"r": ", ".join(missing)}]})
    no_action = list(rated.filter(agreed=True, actions__isnull=True).values_list("ref", flat=True))
    if no_action:
        raise ValidationError({"findings": [_("Agreed findings without an action: %(r)s.") % {
            "r": ", ".join(no_action)}]})
    today = timezone.localdate()
    a.status, a.issued_on = S.ISSUED, today
    save(a, actor, ["status", "issued_on"])
    if a.area_id:
        AuditableArea.objects.filter(pk=a.area_id).update(last_audit_on=today)
    note(a, actor, _("Final report issued."))
    log(a, actor, "internal_audit.issued", findings=a.findings.count())
    owners = set(AuditAction.objects.filter(finding__audit=a).values_list("owner_id", flat=True))
    recipients = sorted(({a.auditee_id} if a.auditee_id else set()) | owners)
    events.emit(events.ISSUED, **events.payload(a, actor, recipient_ids=recipients, title=_(
        "Audit report %(n)s issued") % {"n": a.number}))
    return a


@transaction.atomic
def close_audit(*, actor, audit: Audit) -> Audit:
    """B05 — F09; RG09."""
    a = _lock(audit)
    if not manages(actor, a):
        raise PermissionDenied(perms.MANAGE)
    _transition(a, (S.ISSUED,), S.CLOSED)
    actions = AuditAction.objects.filter(finding__audit=a)
    pending = actions.exclude(status=AuditAction.Status.VERIFIED) if conf.verification_required(a.entity_id) \
        else actions.filter(status=AuditAction.Status.OPEN)
    if pending.exists():
        raise ValidationError({"actions": [_("%(n)s action(s) are not completed yet.") % {"n": pending.count()}]})
    a.status, a.closed_on = S.CLOSED, timezone.localdate()
    save(a, actor, ["status", "closed_on"])
    note(a, actor, _("Audit closed."))
    log(a, actor, "internal_audit.closed")
    events.emit(events.CLOSED, **events.payload(a, actor))
    return a


@transaction.atomic
def cancel_audit(*, actor, audit: Audit, reason: str) -> Audit:
    a = _lock(audit)
    if not manages(actor, a):
        raise PermissionDenied(perms.MANAGE)
    _transition(a, (S.PLANNED, S.FIELDWORK), S.CANCELLED)
    a.status, a.cancel_reason = S.CANCELLED, required(reason, "reason", _("Give the reason."))[:300]
    save(a, actor, ["status", "cancel_reason"])
    note(a, actor, _("Cancelled: %(r)s") % {"r": a.cancel_reason})
    log(a, actor, "internal_audit.cancelled")
    events.emit(events.CANCELLED, **events.payload(a, actor))
    return a


@transaction.atomic
def add_note(*, actor, audit: Audit, text: str) -> AuditNote:
    a = audit
    if a.status not in Audit.ACTIVE or not (audits(actor, a) or is_auditee(actor, a)):
        raise PermissionDenied(perms.AUDIT)
    return note(a, actor, required(text, "text", _("Write the note.")), automatic=False)
