"""F14, F15 — job offers (approval above the indicative salary, SoD — D3) and hire (hr.interface — D1)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
from typing import Any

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
from ..models import Application, JobOffer, MessageTemplate, Opening, StageRole
from ..settings import as_int
from . import applications as apps
from . import messages
from .common import actor_or_none, can, holders, notify, recruiters, require, require_manage, touch

OS = JobOffer.Status
FIELDS = ("salary", "currency", "start_on", "contract_type_code", "ends_on", "probation_months", "benefits",
          "respond_by", "note")


def _stage(a: Application, role: str):
    return a.opening.stages.filter(role=role).first()


def _check(o: JobOffer) -> None:
    errors = {}
    if o.salary is None or o.salary <= 0:
        errors["salary"] = [_("Invalid amount.")]
    if not o.start_on:
        errors["start_on"] = [_("This field is required.")]
    if o.ends_on and o.start_on and o.ends_on < o.start_on:
        errors["ends_on"] = [_("The end is before the start.")]
    if errors:
        raise ValidationError(errors)


@transaction.atomic
def save_offer(*, actor, application: Application, data: dict[str, Any], offer: JobOffer | None = None) -> JobOffer:
    """F14 — only one live offer per application; only a draft changes."""
    require_manage(actor, application.opening)
    if application.status != Application.Status.OPEN:
        raise InvalidTransition(application.status, "offer")
    if offer is None and application.offers.exclude(status__in=[OS.DECLINED, OS.EXPIRED, OS.WITHDRAWN]).exists():
        raise ValidationError({"application": [_("This application already has a live offer.")]})
    o = offer or JobOffer(entity_id=application.entity_id, application=application, created_by=actor_or_none(actor),
                          currency=application.entity.currency)
    if offer is not None and o.status != OS.DRAFT:
        raise InvalidTransition(o.status, "update")
    for k, v in data.items():
        if k not in FIELDS:
            raise ValidationError({k: [_("This field cannot be set here.")]})
        setattr(o, k, v)
    if not o.respond_by:
        o.respond_by = timezone.localdate() + dt.timedelta(days=as_int("offer.response_days", o.entity_id))
    _check(o)
    o.updated_by = actor_or_none(actor)
    o.save()
    touch(application.candidate)
    return o


def indicative(a: Application) -> Decimal | None:
    r = a.opening.requisition
    return r.salary if r is not None else None


@transaction.atomic
def offer_action(*, actor, offer: JobOffer, action: str, note: str = "", template: MessageTemplate | None = None
                 ) -> JobOffer:
    o = JobOffer.objects.select_for_update().select_related("application__opening__requisition",
                                                            "application__candidate").get(pk=offer.pk)
    a, eid, uid = o.application, o.entity_id, getattr(actor, "pk", None)
    if action == "submit":
        require_manage(actor, a.opening)
        if o.status != OS.DRAFT:
            raise InvalidTransition(o.status, action)
        ref = indicative(a)
        o.needs_approval = ref is None or o.salary > ref                     # D3
        o.status = OS.PENDING if o.needs_approval else OS.APPROVED
        if o.needs_approval:
            notify("N06", entity_id=eid, title=_("Offer to approve: %(c)s") % {"c": a.candidate.full_name},
                   recipients=holders(eid, perms.APPROVE_OFFER) - {o.created_by_id}, actor=actor,
                   link=f"/recruitment/applications/{a.pk}")
    elif action in ("approve", "refuse"):
        if o.status != OS.PENDING:
            raise InvalidTransition(o.status, action)
        require(actor, perms.APPROVE_OFFER, eid)
        if uid and uid == o.created_by_id:
            raise PermissionDenied(_("Separation of duties: the author of the offer cannot approve it (D3)."))
        if action == "approve":
            o.status, o.approved_by = OS.APPROVED, actor_or_none(actor)
        else:
            if not note.strip():
                raise ValidationError({"note": [_("Give a reason.")]})
            o.status = OS.DRAFT
    elif action == "send":
        require_manage(actor, a.opening)
        if o.status != OS.APPROVED:
            raise InvalidTransition(o.status, action)
        o.status, o.sent_at = OS.SENT, timezone.now()
        stage = _stage(a, StageRole.OFFER)
        if stage and a.stage_id != stage.pk:
            apps.move(actor=actor, application=a, stage=stage, comment=_("Offer sent"), system=True)
        if template is not None:
            messages.send(actor=actor, candidate=a.candidate, application=a, template=template,
                          offer={"salary": f"{o.salary:,.0f} {o.currency}".replace(",", " "),
                                 "start_on": f"{o.start_on:%d/%m/%Y}", "respond_by": f"{o.respond_by:%d/%m/%Y}"})
    elif action in ("accept", "decline"):
        require_manage(actor, a.opening)
        if o.status != OS.SENT:
            raise InvalidTransition(o.status, action)
        o.status, o.answered_at = (OS.ACCEPTED if action == "accept" else OS.DECLINED), timezone.now()
        notify("N06", entity_id=eid, title=_("Offer %(s)s: %(c)s") % {"s": o.get_status_display().lower(),
                                                                       "c": a.candidate.full_name},
               recipients=recruiters(a.opening) | ({a.opening.requisition.requested_by_id}
                                                   if a.opening.requisition_id else set()), actor=actor,
               link=f"/recruitment/applications/{a.pk}")
    elif action == "withdraw":
        require_manage(actor, a.opening)
        if o.status not in (OS.DRAFT, OS.PENDING, OS.APPROVED, OS.SENT):
            raise InvalidTransition(o.status, action)
        o.status = OS.WITHDRAWN
    else:
        raise InvalidTransition(o.status, action)
    if note:
        o.note = note
    o.updated_by = actor_or_none(actor)
    o.save()
    if o.status == OS.DECLINED:
        from ..models import RejectionReason
        apps.withdraw(actor=actor, application=a, system=True, comment=_("Offer declined"),
                      reason=RejectionReason.objects.filter(entity_id=eid, code="WITHDRAWN").first())
    audit.log(actor=actor, action=f"recruitment.offer_{action}", obj=o, data={"note": note or None})
    return o


@transaction.atomic
def hire(*, actor, offer: JobOffer, person: dict[str, Any], weekly_hours: Decimal, contract_type: str = "",
         probation_end: dt.date | None = None) -> dict:
    """F15 — RG12: from an accepted offer; D1: draft employee + draft contract by hr.interface; RG10."""
    o = JobOffer.objects.select_for_update().select_related("application__opening", "application__candidate").get(
        pk=offer.pk)
    a = o.application
    require(actor, perms.HIRE, o.entity_id)
    if o.status != OS.ACCEPTED or a.status != Application.Status.OPEN:
        raise InvalidTransition(o.status, "hire")
    c, opening = a.candidate, a.opening
    if c.employee_id:
        result = {"employee_id": str(c.employee_id), "internal": True}         # career move: HR is informed
    else:
        person = {"last_name": c.last_name, "first_names": c.first_names, "phone": c.phone,
                  "personal_email": c.email, **person}
        result = hr.hire_candidate(actor=actor, entity_id=o.entity_id, person=person, contract={
            "contract_type": contract_type or o.contract_type_code, "starts_on": o.start_on, "ends_on": o.ends_on,
            "job_id": opening.job_id, "unit_id": opening.unit_id, "base_salary": o.salary, "currency": o.currency,
            "weekly_hours": weekly_hours, "probation_end": probation_end})
    a.status, a.closed_at, a.employee_id = Application.Status.HIRED, timezone.now(), result["employee_id"]
    hired_stage = _stage(a, StageRole.HIRED)
    previous = a.stage
    a.stage = hired_stage or a.stage
    a.save(update_fields=["status", "closed_at", "employee", "stage", "updated_at"])
    from ..models import StageMove
    StageMove.objects.create(application=a, from_stage=previous, to_stage=a.stage, status=a.status,
                             by=actor_or_none(actor))
    hires = opening.applications.filter(status=Application.Status.HIRED).count()
    if hires >= opening.headcount and opening.status in Opening.OPEN:                  # RG10
        opening.status, opening.filled_at = Opening.Status.FILLED, timezone.now()
        opening.save(update_fields=["status", "filled_at", "updated_at"])
        result["opening_filled"] = True
        still = opening.applications.filter(status=Application.Status.OPEN).count()
        if still:
            notify("N07", entity_id=o.entity_id, title=_("%(o)s filled: %(n)s applications still open") % {
                "o": opening.title, "n": still}, recipients=recruiters(opening), actor=actor,
                link=f"/recruitment/openings/{opening.pk}")
    events.emit(events.HIRED, entity_id=o.entity_id, application_id=str(a.pk), employee_id=result["employee_id"],
                opening_id=str(opening.pk), internal=bool(c.employee_id))
    from modules.hr.models import Employee
    emp = Employee.objects.get(pk=result["employee_id"])
    notify("N07", entity_id=o.entity_id, title=_("New hire to complete: %(c)s") % {"c": c.full_name},
           recipients=hr.hr_officers(emp, "hr.add_contract"), actor=actor,
           link=f"/hr/employees/{emp.pk}")
    audit.log(actor=actor, action="recruitment.hired", obj=a, data=result)
    return result


def can_hire(actor, entity_id: int) -> bool:
    return can(actor, perms.HIRE, entity_id)
