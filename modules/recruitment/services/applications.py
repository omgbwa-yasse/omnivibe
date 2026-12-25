"""F07–F10, F18 — applications: entry, referral, internal, CSV import, pipeline moves, closing, transfer."""
from __future__ import annotations

import csv
import io

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr import interface as hr
from omni.core import audit
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

from .. import events
from .. import permissions as perms
from ..models import (
    Application,
    ApplicationComment,
    Candidate,
    MessageTemplate,
    Opening,
    OpeningStage,
    RejectionReason,
    Source,
    StageMove,
    StageRole,
)
from ..settings import as_bool
from . import candidates as cand
from . import messages
from .common import actor_or_none, can_manage_opening, is_recruiter, notify, require_manage, touch
from .openings import ensure_open, first_stage

A = Application.Status


def _deadline_ok(actor, opening: Opening) -> None:
    """RG14 — past the deadline, only a recruiter enters an application, and only if P08."""
    if opening.deadline and opening.deadline < timezone.localdate():
        if not (can_manage_opening(actor, opening) and as_bool("applications.after_deadline", opening.entity_id)):
            raise ValidationError({"opening": [_("The deadline has passed.")]})


def _source(entity_id: int, code: str) -> Source | None:
    return Source.objects.filter(entity_id=entity_id, code=code).first()


def _create(*, actor, candidate: Candidate, opening: Opening, source: Source | None, referrer=None,
            internal: bool = False) -> Application:
    if candidate.entity_id != opening.entity_id:
        raise ValidationError({"candidate": [_("Unknown value.")]})
    if Application.objects.filter(candidate=candidate, opening=opening, status=A.OPEN).exists():
        raise ValidationError({"candidate": [_("This candidate already has an open application on this opening.")]})
    stage = first_stage(opening)
    a = Application.objects.create(entity_id=opening.entity_id, candidate=candidate, opening=opening, stage=stage,
                                   source=source, referrer=referrer, internal=internal, moved_at=timezone.now(),
                                   created_by=actor_or_none(actor))
    StageMove.objects.create(application=a, to_stage=stage, status=A.OPEN, by=actor_or_none(actor))
    touch(candidate)
    notify("N03", entity_id=a.entity_id, title=_("New application: %(c)s — %(o)s") % {
        "c": candidate.full_name, "o": opening.title}, recipients={opening.recruiter_id}, actor=actor,
        link=f"/recruitment/openings/{opening.pk}")
    return a


@transaction.atomic
def apply(*, actor, opening: Opening, candidate: Candidate, source: Source | None = None) -> Application:
    """F07 — entry by the recruiter."""
    require_manage(actor, opening)
    ensure_open(opening)
    _deadline_ok(actor, opening)
    return _create(actor=actor, candidate=candidate, opening=opening, source=source)


@transaction.atomic
def refer(*, actor, opening: Opening, data: dict, note: str = "") -> Application:
    """F07 — referral by any employee of the entity (source « Cooptation », referrer kept)."""
    ensure_open(opening)
    _deadline_ok(actor, opening)
    if hr.employee_for_user(actor.pk, opening.entity_id) is None and not is_recruiter(actor, opening.entity_id):
        raise PermissionDenied(perms.REQUEST)
    dups = cand.duplicates(opening.entity_id, data.get("email", ""), data.get("phone", ""))
    c = dups[0] if dups else cand.save_candidate(actor=actor, entity_id=opening.entity_id,
                                                 data={**data, "notes": note}, system=True)
    return _create(actor=actor, candidate=c, opening=opening, source=_source(opening.entity_id, "REFERRAL"),
                   referrer=actor)


@transaction.atomic
def apply_internal(*, actor, opening: Opening) -> Application:
    """F04 — an employee applies to an internal opening; their candidate file is linked to their employee file."""
    ensure_open(opening)
    if not opening.internal:
        raise ValidationError({"opening": [_("This opening is not published internally.")]})
    _deadline_ok(actor, opening)
    emp = hr.employee_for_user(actor.pk, opening.entity_id)
    if emp is None:
        raise PermissionDenied(_("Only an employee of this entity can apply internally."))
    c = Candidate.objects.filter(entity_id=opening.entity_id, employee=emp, anonymized_at__isnull=True).first()
    if c is None:
        c = Candidate.objects.create(entity_id=opening.entity_id, employee=emp, last_name=emp.last_name,
                                     first_names=emp.first_names, email=(emp.work_email or emp.personal_email).lower(),
                                     phone=emp.work_phone or emp.phone, created_by=actor_or_none(actor),
                                     last_activity_at=timezone.now())
    return _create(actor=actor, candidate=c, opening=opening, source=_source(opening.entity_id, "INTERNAL"),
                   internal=True)


def import_csv(*, actor, opening: Opening, content: str, simulate: bool = True) -> dict:
    """S11 — `nom;prenom;email;telephone;source`; simulation first, nothing written with errors."""
    require_manage(actor, opening)
    ensure_open(opening)
    rows = list(csv.DictReader(io.StringIO(content.lstrip("\ufeff")), delimiter=";"))
    report = {"rows": len(rows), "created": 0, "linked": 0, "errors": []}
    plan = []
    for i, r in enumerate(rows, start=2):
        last, email, phone = (r.get("nom") or "").strip(), (r.get("email") or "").strip(), \
            (r.get("telephone") or "").strip()
        if not last or not (email or phone):
            report["errors"].append({"line": i, "error": _("Name and email or phone are required.")})
            continue
        dups = cand.duplicates(opening.entity_id, email, phone)
        report["linked" if dups else "created"] += 1
        plan.append((r, dups[0] if dups else None))
    if simulate or report["errors"]:
        return report
    with transaction.atomic():
        for r, existing in plan:
            c = existing or cand.save_candidate(actor=actor, entity_id=opening.entity_id, data={
                "last_name": r["nom"].strip(), "first_names": (r.get("prenom") or "").strip(),
                "email": (r.get("email") or "").strip(), "phone": (r.get("telephone") or "").strip()})
            if not Application.objects.filter(candidate=c, opening=opening, status=A.OPEN).exists():
                _create(actor=actor, candidate=c, opening=opening,
                        source=_source(opening.entity_id, (r.get("source") or "").strip().upper()))
    report["done"] = True
    return report


def _locked(application: Application) -> Application:
    return Application.objects.select_for_update().select_related("opening", "candidate", "stage").get(
        pk=application.pk)


@transaction.atomic
def move(*, actor, application: Application, stage: OpeningStage, comment: str = "", system: bool = False
         ) -> Application:
    """F08 — RG07: the offer and hired stages are reached only by F14 / F15 (`system`)."""
    a = _locked(application)
    if not system:
        require_manage(actor, a.opening)
    if a.status != A.OPEN:
        raise InvalidTransition(a.status, "move")
    if stage.opening_id != a.opening_id:
        raise ValidationError({"stage": [_("Unknown value.")]})
    if stage.role in (StageRole.OFFER, StageRole.HIRED) and not system:
        raise ValidationError({"stage": [_("This stage is reached by an offer or a hire only.")]})
    previous = a.stage
    a.stage, a.moved_at = stage, timezone.now()
    a.save(update_fields=["stage", "moved_at", "updated_at"])
    StageMove.objects.create(application=a, from_stage=previous, to_stage=stage, comment=comment[:500],
                             by=actor_or_none(actor))
    touch(a.candidate)
    if (stage.role == StageRole.INTERVIEW and a.internal and not a.manager_informed
            and as_bool("internal.inform_manager", a.entity_id) and a.candidate.employee_id):
        a.manager_informed = True                                 # D5
        a.save(update_fields=["manager_informed"])
        notify("N03", entity_id=a.entity_id, title=_("%(c)s is interviewed for %(o)s") % {
            "c": a.candidate.full_name, "o": a.opening.title},
            recipients=hr.line_managers(a.candidate.employee), actor=actor, link="/recruitment")
    events.emit(events.APPLICATION_MOVED, entity_id=a.entity_id, application_id=str(a.pk), stage=stage.name,
                role=stage.role)
    return a


def _close(*, actor, a: Application, status: str, reason: RejectionReason | None, template: MessageTemplate | None,
           subject: str, body: str, comment: str) -> Application:
    send = template is not None or body.strip()
    if not send and as_bool("closing.message_required", a.entity_id):
        raise ValidationError({"template": [_("Send a message to the candidate (RG08).")]})
    if reason is not None and reason.entity_id != a.entity_id:
        raise ValidationError({"reason": [_("Unknown value.")]})
    a.status, a.rejection_reason, a.closed_at = status, reason, timezone.now()
    a.save(update_fields=["status", "rejection_reason", "closed_at", "updated_at"])
    StageMove.objects.create(application=a, from_stage=a.stage, to_stage=a.stage, status=status,
                             comment=comment[:500], by=actor_or_none(actor))
    if send:
        messages.send(actor=actor, candidate=a.candidate, application=a, template=template, subject=subject,
                      body=body)
    touch(a.candidate)
    audit.log(actor=actor, action=f"recruitment.application_{status}", obj=a,
              data={"reason": reason.code if reason else None})
    return a


@transaction.atomic
def reject(*, actor, application: Application, reason: RejectionReason, template: MessageTemplate | None = None,
           subject: str = "", body: str = "", comment: str = "", system: bool = False) -> Application:
    """F09 — RG08: reason required, message unless P10 is off."""
    a = _locked(application)
    if not system:
        require_manage(actor, a.opening)
    if a.status != A.OPEN:
        raise InvalidTransition(a.status, "reject")
    if reason is None:
        raise ValidationError({"reason": [_("Give a reason.")]})
    return _close(actor=actor, a=a, status=A.REJECTED, reason=reason, template=template, subject=subject, body=body,
                  comment=comment)


@transaction.atomic
def withdraw(*, actor, application: Application, reason: RejectionReason | None = None, comment: str = "",
             system: bool = False) -> Application:
    a = _locked(application)
    if not system:
        own = a.internal and a.candidate.employee_id and a.candidate.employee.user_id == getattr(actor, "pk", None)
        if not own:
            require_manage(actor, a.opening)
    if a.status != A.OPEN:
        raise InvalidTransition(a.status, "withdraw")
    a.status, a.rejection_reason, a.closed_at = A.WITHDRAWN, reason, timezone.now()
    a.save(update_fields=["status", "rejection_reason", "closed_at", "updated_at"])
    StageMove.objects.create(application=a, from_stage=a.stage, to_stage=a.stage, status=A.WITHDRAWN,
                             comment=comment[:500], by=actor_or_none(actor))
    return a


@transaction.atomic
def reopen(*, actor, application: Application, comment: str = "") -> Application:
    a = _locked(application)
    require_manage(actor, a.opening)
    if a.status not in (A.REJECTED, A.WITHDRAWN) or a.opening.status not in Opening.OPEN:
        raise InvalidTransition(a.status, "reopen")
    if Application.objects.filter(candidate=a.candidate, opening=a.opening, status=A.OPEN).exists():
        raise InvalidTransition(a.status, "reopen")
    a.status, a.rejection_reason, a.closed_at = A.OPEN, None, None
    a.save(update_fields=["status", "rejection_reason", "closed_at", "updated_at"])
    StageMove.objects.create(application=a, from_stage=a.stage, to_stage=a.stage, status=A.OPEN,
                             comment=comment[:500], by=actor_or_none(actor))
    audit.log(actor=actor, action="recruitment.application_reopened", obj=a)
    return a


@transaction.atomic
def transfer(*, actor, application: Application, opening: Opening) -> Application:
    """F10 — new application on the other opening; the original is closed as transferred."""
    a = _locked(application)
    require_manage(actor, a.opening)
    require_manage(actor, opening)
    if a.status != A.OPEN or opening.pk == a.opening_id:
        raise InvalidTransition(a.status, "transfer")
    ensure_open(opening)
    new = _create(actor=actor, candidate=a.candidate, opening=opening, source=_source(a.entity_id, "TRANSFER"),
                  internal=a.internal)
    a.status, a.transferred_to, a.closed_at = A.TRANSFERRED, new, timezone.now()
    a.save(update_fields=["status", "transferred_to", "closed_at", "updated_at"])
    StageMove.objects.create(application=a, from_stage=a.stage, to_stage=a.stage, status=A.TRANSFERRED,
                             comment=opening.number, by=actor_or_none(actor))
    return new


@transaction.atomic
def bulk(*, actor, applications: list[Application], action: str, stage: OpeningStage | None = None,
         reason: RejectionReason | None = None, template: MessageTemplate | None = None) -> int:
    """S10 — move or reject several applications at once."""
    n = 0
    for a in applications:
        if action == "move":
            move(actor=actor, application=a, stage=stage)
        elif action == "reject":
            reject(actor=actor, application=a, reason=reason, template=template)
        else:
            raise ValidationError({"action": [_("Unknown action.")]})
        n += 1
    return n


def comment(*, actor, application: Application, text: str) -> ApplicationComment:
    """F18 — mentions @name are notified by the UI layer through module 5."""
    if not text.strip():
        raise ValidationError({"text": [_("This field is required.")]})
    return ApplicationComment.objects.create(entity_id=application.entity_id, application=application,
                                             text=text.strip(), created_by=actor_or_none(actor))
