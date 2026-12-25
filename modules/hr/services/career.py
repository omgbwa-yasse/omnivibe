"""F10–F13 — hiring, career movements, interim, exits (pattern T4, docs/05 CareerMovement and Exit)."""
from __future__ import annotations

import datetime as dt
from typing import Any

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.errors import InvalidTransition

from .. import events
from .. import permissions as perms
from ..models import (
    CareerMovement,
    ChecklistItem,
    ChecklistRun,
    ChecklistTemplate,
    Contract,
    Employee,
    Exit,
    ExitReason,
    JobAssignment,
    NoticeRule,
)
from ..selectors import conditions_on, contract_in_force, protected_suspension
from ..settings import as_bool, as_int, setting
from . import contract as contracts
from .common import actor_or_none, check_unit, hr_officers_of, managers_of, notify, require_on, save, \
    separation_of_duties

M = CareerMovement.Status
K = CareerMovement.Kind
X = Exit.Status


# ── Checklists (SD06, SD08) ───────────────────────────────────────────────────────────────────
def start_checklist(employee: Employee, kind: str, on: dt.date, actor=None) -> ChecklistRun | None:
    """Copy the template of the employee type (or the general one); tasks in module 12 if it is loaded."""
    tpl = (ChecklistTemplate.objects.filter(entity_id=employee.entity_id, kind=kind, is_active=True)
           .filter(Q(employee_type_id=employee.employee_type_id) | Q(employee_type__isnull=True))
           .order_by("employee_type_id").last())
    if tpl is None:
        return None
    run = ChecklistRun.objects.create(entity_id=employee.entity_id, employee=employee, template=tpl, kind=kind,
                                      reference_date=on, created_by=actor_or_none(actor))
    for item in tpl.items.all():
        ChecklistItem.objects.create(run=run, code=item.code, label=item.label, order=item.order,
                                     due_on=on + dt.timedelta(days=item.due_days))
    _tasks_for(run, actor)
    return run


def _tasks_for(run: ChecklistRun, actor) -> None:
    """Module 12 is optional: tasks are created through its public service when it is installed."""
    from django.apps import apps
    if not apps.is_installed("modules.tasks"):
        return
    from modules.tasks.services.task import create_task
    for item in run.items.all():
        task = create_task(actor=actor, entity_id=run.entity_id, title=f"{item.label} — {run.employee.full_name}",
                           due_on=item.due_on, unit_id=run.employee.unit_id, system=True,
                           source=("hr.employee", str(run.employee_id), run.employee.number))
        item.task_id = str(task.pk)
        item.save(update_fields=["task_id"])


@transaction.atomic
def check_item(*, actor, item: ChecklistItem, done: bool = True, note: str = "") -> ChecklistItem:
    run = item.run
    require_on(actor, perms.CHANGE, run.employee)
    item.done_on = timezone.localdate() if done else None
    item.done_by = actor_or_none(actor) if done else None
    item.note = note[:200]
    item.save(update_fields=["done_on", "done_by", "note"])
    open_left = run.items.filter(done_on__isnull=True).exists()
    run.status = ChecklistRun.Status.OPEN if open_left else ChecklistRun.Status.DONE
    run.save(update_fields=["status", "updated_at"])
    audit.log(actor=actor, action="hr.checklist_item", obj=run.employee, data={"item": item.label, "done": done})
    return item


# ── F10 ───────────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def hire(*, actor, contract: Contract, create_user: bool = False, system: bool = False) -> CareerMovement:
    """F10 — Hiring of a draft contract: onboarding checklist, hiring movement, optional user account."""
    employee = contract.employee
    require_on(actor, perms.ADD_CONTRACT, employee, system=system)
    if contract.status != Contract.Status.DRAFT:
        raise InvalidTransition(contract.status, "hire")
    if employee.movements.filter(kind=K.HIRE, status=M.APPLIED, effective_on=contract.starts_on).exists():
        raise ValidationError({"__all__": [_("This hiring is already recorded.")]})
    mv = CareerMovement.objects.create(
        entity_id=employee.entity_id, employee=employee, kind=K.HIRE, status=M.APPLIED,
        effective_on=contract.starts_on, unit_id=contract.unit_id, job_id=contract.job_id,
        position_id=contract.position_id, category=contract.category, step=contract.step,
        base_salary=contract.base_salary, weekly_hours=contract.weekly_hours, applied_at=timezone.now(),
        created_by=actor_or_none(actor))
    start_checklist(employee, ChecklistTemplate.Kind.ONBOARDING, contract.starts_on, actor)
    if create_user and as_bool("hire.propose_user_account", employee.entity_id) and employee.user_id is None:
        _create_account(employee)
    audit.log(actor=actor, action=events.EMPLOYEE_HIRED, obj=employee, data={"contract": contract.number})
    events.emit(events.EMPLOYEE_HIRED, **events.contract_payload(contract, actor))
    return mv


def _create_account(employee: Employee) -> None:
    User = get_user_model()
    base = (employee.work_email or employee.number).lower()
    username = base if not User.objects.filter(username=base).exists() else f"{base}.{employee.number.lower()}"
    user = User.objects.create(username=username, email=employee.work_email, first_name=employee.first_names[:150],
                               last_name=employee.last_name[:150], is_active=True)
    user.set_unusable_password()
    user.save(update_fields=["password"])
    employee.user = user
    employee.save(update_fields=["user", "updated_at"])


def on_recruitment_hired(event: str, payload: dict) -> None:
    """Event `recruitment.hired` (module 34): file and contract are prepared as drafts, never activated (F10 1a)."""
    from .employee import create_employee
    if payload.get("employee_id"):
        return                    # 34 decision D1: already created by interface.hire_candidate (and notified)
    data = payload.get("employee") or {}
    entity_id = payload["entity_id"]
    employee = create_employee(actor=None, entity_id=entity_id, data=data, confirm_not_duplicate="recruitment",
                               system=True)
    officers = hr_officers_of(employee, perms.ADD)
    notify("N05", employee, title=_("Hiring to finalise: %(n)s") % {"n": employee.full_name}, recipients=officers)


# ── F11 / F12 ─────────────────────────────────────────────────────────────────────────────────
MOVEMENT_FIELDS = ("kind", "effective_on", "ends_on", "unit", "position", "job", "category", "step", "base_salary",
                   "weekly_hours", "target_entity", "target_organisation", "reason")


@transaction.atomic
def create_movement(*, actor, employee: Employee, data: dict[str, Any], system: bool = False) -> CareerMovement:
    """F11 — Draft movement; submitted at once when its kind needs approval (P11)."""
    employee = Employee.objects.select_for_update().get(pk=employee.pk)
    require_on(actor, perms.ADD_MOVEMENT, employee, system=system)
    if not employee.is_working:
        raise InvalidTransition(employee.status, "movement")
    unknown = sorted(set(data) - set(MOVEMENT_FIELDS) - {f"{f}_id" for f in MOVEMENT_FIELDS})
    if unknown:
        raise ValidationError({f: [_("This field cannot be set here.")] for f in unknown})
    mv = CareerMovement(entity_id=employee.entity_id, employee=employee, created_by=actor_or_none(actor),
                        system_proposal=system, **data)
    if mv.kind in (K.HIRE, K.EXIT):
        raise ValidationError({"kind": [_("Use hiring or exit for this.")]})
    mv.full_clean()
    check_unit(employee.entity_id, mv.unit_id)
    last = employee.assignments.filter(kind=JobAssignment.Kind.PRIMARY).order_by("-starts_on").first()
    if last and mv.effective_on < last.starts_on:
        raise ValidationError({"effective_on": [_("Before the current assignment.")]})
    if mv.kind == K.INTER_ENTITY and (mv.target_entity_id is None or mv.target_entity_id == employee.entity_id
                                      or mv.target_entity.organisation_id != employee.entity.organisation_id):
        raise ValidationError({"target_entity": [_("Choose another entity of the organisation.")]})
    if mv.kind == K.SECONDMENT and not (mv.ends_on and (mv.target_entity_id or mv.target_organisation)):
        raise ValidationError({"ends_on": [_("A secondment needs a host and an end date.")]})
    contract = contract_in_force(employee, mv.effective_on)
    if contract:
        mv.previous = {k: str(v) if v is not None else None
                       for k, v in conditions_on(contract, mv.effective_on).items()}
    if not system and mv.kind in (setting("movement.approval_kinds", employee.entity_id) or []):
        mv.status = M.SUBMITTED
    else:
        mv.status = M.APPROVED
    mv.save()
    audit.log(actor=actor, action="hr.movement_created", obj=mv, data={"kind": mv.kind, "status": mv.status})
    if mv.status == M.SUBMITTED:
        notify("N07", employee, title=_("Movement to approve: %(k)s — %(n)s") % {
            "k": mv.get_kind_display(), "n": employee.full_name},
            recipients=hr_officers_of(employee, perms.APPROVE_MOVEMENT), actor=actor)
    elif mv.effective_on <= timezone.localdate():
        apply_movement(movement=mv, actor=actor)
    return mv


@transaction.atomic
def approve_movement(*, actor, movement: CareerMovement) -> CareerMovement:
    mv = CareerMovement.objects.select_for_update().get(pk=movement.pk)
    require_on(actor, perms.APPROVE_MOVEMENT, mv.employee)
    if mv.status != M.SUBMITTED:
        raise InvalidTransition(mv.status, "approve")
    separation_of_duties(mv.created_by_id, actor, "SoD1")
    mv.status, mv.approved_by = M.APPROVED, actor_or_none(actor)
    save(mv, actor, ["status", "approved_by"])
    audit.log(actor=actor, action="hr.movement_approved", obj=mv)
    if mv.effective_on <= timezone.localdate():
        apply_movement(movement=mv, actor=actor)
    return mv


@transaction.atomic
def reject_movement(*, actor, movement: CareerMovement, reason: str) -> CareerMovement:
    mv = CareerMovement.objects.select_for_update().get(pk=movement.pk)
    require_on(actor, perms.APPROVE_MOVEMENT, mv.employee)
    if mv.status != M.SUBMITTED:
        raise InvalidTransition(mv.status, "reject")
    if not reason.strip():
        raise ValidationError({"reason": [_("Give the reason.")]})
    mv.status, mv.rejection_reason = M.REJECTED, reason.strip()
    save(mv, actor, ["status", "rejection_reason"])
    audit.log(actor=actor, action="hr.movement_rejected", obj=mv, data={"reason": reason.strip()})
    return mv


@transaction.atomic
def cancel_movement(*, actor, movement: CareerMovement) -> CareerMovement:
    mv = CareerMovement.objects.select_for_update().get(pk=movement.pk)
    require_on(actor, perms.ADD_MOVEMENT, mv.employee)
    if mv.status not in (M.DRAFT, M.SUBMITTED, M.APPROVED):
        raise InvalidTransition(mv.status, "cancel")
    mv.status = M.CANCELLED
    save(mv, actor, ["status"])
    audit.log(actor=actor, action="hr.movement_cancelled", obj=mv)
    return mv


AMENDING = ("base_salary", "category", "step", "job", "unit", "position", "weekly_hours")


@transaction.atomic
def apply_movement(*, movement: CareerMovement, actor=None) -> CareerMovement:
    """Approved → applied at the effective date. RG21: an amendment carries contract changes; RG22: other entity."""
    mv = CareerMovement.objects.select_for_update().select_related("employee").get(pk=movement.pk)
    if mv.status != M.APPROVED:
        raise InvalidTransition(mv.status, "apply")
    employee = mv.employee
    contract = contract_in_force(employee, mv.effective_on)
    if mv.kind == K.INTER_ENTITY:
        _transfer_entity(mv, contract, actor)
    elif mv.kind == K.SECONDMENT:
        JobAssignment.objects.create(entity_id=employee.entity_id, employee=employee,
                                     kind=JobAssignment.Kind.SECONDMENT, unit_id=mv.unit_id or employee.unit_id,
                                     starts_on=mv.effective_on, ends_on=mv.ends_on, movement_id=mv.pk,
                                     note=mv.target_organisation or str(mv.target_entity or ""))
    elif contract is not None:
        changes = {f: getattr(mv, f) for f in AMENDING if getattr(mv, f) not in (None, "")}
        if changes:
            keys = set(changes)
            kind = ("salary" if keys <= {"base_salary"} else "hours" if keys <= {"weekly_hours"}
                    else "grade" if keys <= {"category", "step", "base_salary"} else "job")
            a, _w = contracts.create_amendment(
                actor=actor, contract=contract, movement_id=mv.pk, system=True,
                data={"kind": kind, "effective_on": mv.effective_on,
                      "note": f"{mv.get_kind_display()} — {mv.reason}"[:500], **changes})
            contracts.sign_amendment(actor=actor, amendment=a, signed_on=mv.effective_on, system=True)
    mv.status, mv.applied_at = M.APPLIED, timezone.now()
    mv.save(update_fields=["status", "applied_at", "updated_at"])
    audit.log(actor=actor, action=events.MOVEMENT_APPLIED, obj=mv, data={"kind": mv.kind})
    events.emit(events.MOVEMENT_APPLIED, **events.employee_payload(
        employee, actor, movement_id=str(mv.pk), kind=mv.kind, effective_on=str(mv.effective_on),
        retroactive=mv.effective_on < timezone.localdate()))
    notify("N07", employee, title=_("%(k)s applied — %(n)s") % {"k": mv.get_kind_display(), "n": employee.full_name},
           recipients=managers_of(employee) | {employee.user_id or 0}, actor=actor)
    return mv


def _transfer_entity(mv: CareerMovement, contract: Contract | None, actor) -> None:
    """RG22 — the contract of entity A ends (no exit from the organisation); a draft contract is prepared in B,
    with the same number and seniority: the file moves to entity B."""
    employee = mv.employee
    day_before = mv.effective_on - dt.timedelta(days=1)
    if contract is not None:
        contracts.terminate_contract(contract=contract, on=day_before, note=_("Transfer to another entity"),
                                     actor=actor)
    employee.entity_id = mv.target_entity_id
    employee.unit = None
    employee.save(update_fields=["entity", "unit", "updated_at"])
    if contract is not None:
        from ..models import CollectiveAgreement, ContractType, Job
        target = mv.target_entity_id
        ctype = ContractType.objects.filter(entity_id=target, code=contract.contract_type.code).first()
        job = mv.job if mv.job and mv.job.entity_id == target else \
            Job.objects.filter(entity_id=target, code=contract.job.code).first()
        if ctype and job and mv.unit_id:
            cond = conditions_on(contract, day_before)
            new = Contract(entity_id=target, employee=employee, contract_type=ctype, starts_on=mv.effective_on,
                           ends_on=contract.ends_on if contract.ends_on and contract.ends_on > mv.effective_on
                           else None,
                           job=job, unit_id=mv.unit_id, base_salary=mv.base_salary or cond["base_salary"],
                           currency=mv.target_entity.currency, weekly_hours=mv.weekly_hours or cond["weekly_hours"],
                           category=mv.category or cond["category"], step=mv.step or cond["step"],
                           agreement=CollectiveAgreement.objects.filter(
                               entity_id=target, code=getattr(contract.agreement, "code", "")).first(),
                           created_by=actor_or_none(actor))
            from omni.core import sequences
            new.number = sequences.next_number(name="hr_contract", pattern=setting("numbering.contract_pattern",
                                                                                   target),
                                               entity=mv.target_entity, on=timezone.localdate(), reset="yearly",
                                               type_code=ctype.code)
            new.save()


@transaction.atomic
def start_acting(*, actor, employee: Employee, unit_id: int, position_id: int | None, starts_on: dt.date,
                 ends_on: dt.date | None, note: str = "") -> JobAssignment:
    """F12 — interim on a position (RG23)."""
    require_on(actor, perms.ADD_MOVEMENT, employee)
    check_unit(employee.entity_id, unit_id)
    if not employee.is_working:
        raise InvalidTransition(employee.status, "acting")
    if position_id and employee.assignments.filter(kind="primary", position_id=position_id,
                                                   ends_on__isnull=True).exists():
        raise ValidationError({"position": [_("The employee already holds this position.")]})
    contract = contract_in_force(employee, starts_on)
    if contract is None or ends_on and contract.ends_on and ends_on > contract.ends_on:
        raise ValidationError({"ends_on": [_("The interim must fall within the employee's contract.")]})
    a = JobAssignment.objects.create(entity_id=employee.entity_id, employee=employee, kind=JobAssignment.Kind.ACTING,
                                     unit_id=unit_id, position_id=position_id, starts_on=starts_on, ends_on=ends_on,
                                     note=note, created_by=actor_or_none(actor))
    audit.log(actor=actor, action=events.ACTING_STARTED, obj=employee, data={"unit": unit_id, "position": position_id})
    events.emit(events.ACTING_STARTED, **events.employee_payload(
        employee, actor, acting_unit_id=unit_id, acting_position_id=position_id, starts_on=str(starts_on),
        ends_on=str(ends_on) if ends_on else None))
    return a


@transaction.atomic
def end_acting(*, actor, assignment: JobAssignment, on: dt.date | None = None) -> JobAssignment:
    if actor is not None:
        require_on(actor, perms.ADD_MOVEMENT, assignment.employee)
    if assignment.kind != JobAssignment.Kind.ACTING:
        raise InvalidTransition(assignment.kind, "end_acting")
    assignment.ends_on = on or timezone.localdate()
    assignment.save(update_fields=["ends_on", "updated_at"])
    events.emit(events.ACTING_ENDED, **events.employee_payload(assignment.employee, actor,
                                                               acting_unit_id=assignment.unit_id))
    return assignment


# ── F13 ───────────────────────────────────────────────────────────────────────────────────────
def seniority_months(employee: Employee, on: dt.date) -> int:
    start = employee.seniority_from or employee.hired_on
    return contracts.months_between(start, on - dt.timedelta(days=1)) if start and start < on else 0


def proposed_notice(employee: Employee, contract: Contract, reason: ExitReason, on: dt.date) -> int:
    if not reason.requires_notice or contract.probation_status == Contract.Probation.RUNNING:
        return 0
    months = seniority_months(employee, on)
    rules = NoticeRule.objects.filter(entity_id=employee.entity_id, min_seniority_months__lte=months)
    rule = (rules.filter(category=contract.category).order_by("-min_seniority_months").first()
            or rules.filter(category="").order_by("-min_seniority_months").first())
    return rule.notice_days if rule else 0


@transaction.atomic
def start_exit(*, actor, employee: Employee, reason: ExitReason, notified_on: dt.date, motive: str = "",
               notice_days: int | None = None, notice_override_reason: str = "", effective_on: dt.date | None = None,
               rehireable: bool | None = None, rehire_note: str = "", system: bool = False) -> Exit:
    """F13 — Draft exit with the proposed notice (NoticeRule); RG17, RG24."""
    employee = Employee.objects.select_for_update().get(pk=employee.pk)
    require_on(actor, perms.MANAGE_EXIT, employee, system=system)
    contract = contract_in_force(employee, notified_on) or employee.contracts.filter(
        status__in=[Contract.Status.SIGNED, Contract.Status.ACTIVE]).first()
    if contract is None:
        raise ValidationError({"__all__": [_("The employee has no contract in force.")]})
    if employee.exits.filter(status__in=Exit.OPEN).exists():
        raise ValidationError({"__all__": [_("An exit is already in progress.")]})
    if reason.entity_id != employee.entity_id or not reason.is_active:
        raise ValidationError({"reason": [_("Choose an active reason of this entity.")]})
    if reason.requires_motive and len(motive.strip()) < 20:                                   # RG24
        raise ValidationError({"motive": [_("Give the written motive (20 characters at least).")]})
    if not reason.allowed_when_protected and protected_suspension(contract, notified_on):     # RG17
        raise ValidationError({"reason": [_("Not allowed while the contract is suspended for this reason.")]})
    proposed = proposed_notice(employee, contract, reason, notified_on)
    notice = proposed if notice_days is None else notice_days
    if notice != proposed and not notice_override_reason.strip():
        raise ValidationError({"notice_override_reason": [_("Give the reason for another notice.")]})
    last_day = effective_on or (notified_on + dt.timedelta(days=notice))
    if last_day < notified_on:
        raise ValidationError({"effective_on": [_("The last day is before the notification.")]})
    ex = Exit.objects.create(entity_id=employee.entity_id, employee=employee, contract=contract, reason=reason,
                             notified_on=notified_on, proposed_notice_days=proposed, notice_days=notice,
                             notice_override_reason=notice_override_reason.strip(), effective_on=last_day,
                             motive=motive.strip(), rehireable=rehireable, rehire_note=rehire_note,
                             created_by=actor_or_none(actor))
    audit.log(actor=actor, action="hr.exit_created", obj=employee, data={"reason": reason.code, "exit": str(ex.pk)})
    return ex


@transaction.atomic
def notify_exit(*, actor, exit: Exit) -> Exit:
    """Draft → notified; dismissals then wait for approval (SoD2), the others are approved at once."""
    ex = Exit.objects.select_for_update().select_related("employee", "reason", "contract").get(pk=exit.pk)
    require_on(actor, perms.MANAGE_EXIT, ex.employee)
    if ex.status != X.DRAFT:
        raise InvalidTransition(ex.status, "notify")
    ex.status = X.NOTIFIED if ex.reason.is_dismissal else X.APPROVED
    save(ex, actor, ["status"])
    _offboarding(ex, actor)
    audit.log(actor=actor, action=events.EXIT_NOTIFIED, obj=ex.employee, data={"exit": str(ex.pk)})
    events.emit(events.EXIT_NOTIFIED, **events.employee_payload(ex.employee, actor, exit_id=str(ex.pk),
                                                                reason=ex.reason.code,
                                                                effective_on=str(ex.effective_on)))
    notify("N08", ex.employee, title=_("Exit notified: %(n)s, last day %(d)s") % {
        "n": ex.employee.full_name, "d": ex.effective_on.strftime("%d/%m/%Y")},
        recipients=managers_of(ex.employee) | hr_officers_of(ex.employee), actor=actor)
    if ex.status == X.APPROVED and ex.effective_on <= timezone.localdate():
        confirm_exit(exit=ex, actor=actor)
    return ex


def _offboarding(ex: Exit, actor) -> None:
    if not ex.employee.checklists.filter(kind=ChecklistTemplate.Kind.OFFBOARDING, status="open").exists():
        start_checklist(ex.employee, ChecklistTemplate.Kind.OFFBOARDING, ex.effective_on, actor)


@transaction.atomic
def approve_exit(*, actor, exit: Exit) -> Exit:
    ex = Exit.objects.select_for_update().get(pk=exit.pk)
    require_on(actor, perms.APPROVE_EXIT, ex.employee)
    if ex.status != X.NOTIFIED:
        raise InvalidTransition(ex.status, "approve")
    separation_of_duties(ex.created_by_id, actor, "SoD2")
    ex.status, ex.approved_by = X.APPROVED, actor_or_none(actor)
    save(ex, actor, ["status", "approved_by"])
    audit.log(actor=actor, action="hr.exit_approved", obj=ex.employee, data={"exit": str(ex.pk)})
    if ex.effective_on <= timezone.localdate():
        confirm_exit(exit=ex, actor=actor)
    return ex


@transaction.atomic
def cancel_exit(*, actor, exit: Exit, reason: str) -> Exit:
    ex = Exit.objects.select_for_update().get(pk=exit.pk)
    require_on(actor, perms.MANAGE_EXIT, ex.employee)
    if ex.status not in Exit.OPEN:
        raise InvalidTransition(ex.status, "cancel")
    if not reason.strip():
        raise ValidationError({"reason": [_("Give the reason.")]})
    ex.status, ex.cancel_reason = X.CANCELLED, reason.strip()
    save(ex, actor, ["status", "cancel_reason"])
    audit.log(actor=actor, action="hr.exit_cancelled", obj=ex.employee, data={"reason": reason.strip()})
    return ex


@transaction.atomic
def confirm_exit(*, exit: Exit, actor=None) -> Exit:
    """Approved → effective on the last day: contract terminated, employee left, payroll and attendance told."""
    ex = Exit.objects.select_for_update().select_related("employee", "contract", "reason").get(pk=exit.pk)
    if ex.status != X.APPROVED:
        raise InvalidTransition(ex.status, "confirm")
    employee = ex.employee
    if ex.contract.status in (Contract.Status.SIGNED, Contract.Status.ACTIVE):
        if ex.contract.probation_status == Contract.Probation.RUNNING:
            contracts.break_probation_mark(ex.contract)
        contracts.terminate_contract(contract=ex.contract, on=ex.effective_on, note=ex.reason.name, actor=actor)
    ex.status = X.EFFECTIVE
    ex.save(update_fields=["status", "updated_at"])
    employee.status, employee.left_on = Employee.Status.LEFT, ex.effective_on
    employee.rehireable, employee.rehire_note = ex.rehireable, ex.rehire_note
    employee.save(update_fields=["status", "left_on", "rehireable", "rehire_note", "updated_at"])
    CareerMovement.objects.create(entity_id=employee.entity_id, employee=employee, kind=K.EXIT, status=M.APPLIED,
                                  effective_on=ex.effective_on, reason=ex.reason.name, applied_at=timezone.now(),
                                  created_by=actor_or_none(actor))
    if employee.user_id and as_int("exit.account_disable_days", employee.entity_id) == 0:
        type(employee.user).objects.filter(pk=employee.user_id).update(is_active=False)
    audit.log(actor=actor, action=events.EXIT_CONFIRMED, obj=employee, data={"exit": str(ex.pk)})
    events.emit(events.EXIT_CONFIRMED, **events.employee_payload(
        employee, actor, exit_id=str(ex.pk), reason=ex.reason.code, effective_on=str(ex.effective_on),
        severance_eligible=ex.reason.severance_eligible, contract_id=str(ex.contract_id)))
    notify("N09", employee, title=_("Exit effective: %(n)s") % {"n": employee.full_name},
           recipients=hr_officers_of(employee), actor=actor)
    return ex
