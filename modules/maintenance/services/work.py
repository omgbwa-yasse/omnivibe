"""SD05–SD07 services: requests (A01–A03), work orders (A04–A11, A17, A18), plans and generation (A12, A13).

Every state change of docs/05-etats.md is one function here; views never change a status.
"""
from __future__ import annotations

import datetime as dt
import logging
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.activation import ensure_enabled, is_enabled
from omni.core.errors import InvalidTransition
from omni.core.models import Entity, Unit
from omni.core.permissions import PermissionDenied, ensure_perm, entity_members, has_perm
from omni.core.sequences import next_number

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import (
    Equipment,
    FailureCause,
    FailureMode,
    LaborEntry,
    MaintenancePlan,
    MaintenanceRequest,
    PartUsage,
    Remedy,
    SparePart,
    TaskList,
    WorkOrder,
    WorkOrderOperation,
)
from ..selectors import wo_allowed_actions

logger = logging.getLogger("omni.maintenance")
S = WorkOrder.Status
K = WorkOrder.Kind
URGENCY_TO_PRIORITY = {"low": "low", "normal": "normal", "high": "high", "stopped": "urgent"}  # RG07
PLANNING_FIELDS = ("title", "description", "priority", "due_on", "planned_start", "stops_equipment", "contractor",
                   "external_cost", "unit_id")


def _author(actor):
    return actor if getattr(actor, "is_authenticated", False) else None


def _number(entity_id: int, sequence: str) -> str:
    entity = Entity.objects.get(pk=entity_id)
    return next_number(name=f"maintenance.{sequence}", pattern=conf.pattern(entity, sequence), entity=entity,
                       on=timezone.localdate(), reset=conf.RESETS[sequence])


def _locked(wo: WorkOrder) -> WorkOrder:
    return WorkOrder.objects.select_for_update().get(pk=wo.pk)


def _require(wo: WorkOrder, action: str, actor, *, system: bool = False) -> None:
    """State diagram ∩ rights: the same rule as the buttons (selectors.wo_allowed_actions)."""
    if system:
        return
    if action not in wo_allowed_actions(actor, wo):
        probe = {"plan": (S.DRAFT, S.PLANNED), "start": (S.PLANNED,), "hold": (S.IN_PROGRESS,),
                 "resume": (S.ON_HOLD,), "record": (S.IN_PROGRESS,), "complete": (S.IN_PROGRESS,),
                 "validate": (S.DONE,), "reopen": (S.DONE,), "cancel": (S.DRAFT, S.PLANNED, S.ON_HOLD),
                 "update": WorkOrder.OPEN}[action]
        if wo.status not in probe:
            raise InvalidTransition(wo.status, action)
        if action == "validate" and has_perm(actor, perms.VALIDATE, entity_id=wo.entity_id, unit_id=_unit(wo)):
            raise ValidationError({"__all__": [_("You worked on this order: another person must validate it.")]})
        raise PermissionDenied(f"maintenance.{action}")


def _unit(wo: WorkOrder) -> int | None:
    return wo.unit_id or (wo.equipment.site.unit_id if wo.equipment_id else None)


def _save(wo: WorkOrder, actor, fields: list[str]) -> None:
    wo.updated_by = _author(actor)
    wo.save(update_fields=[*fields, "updated_by", "updated_at"])


def _log(wo: WorkOrder, actor, event: str, **data) -> None:
    audit.log(actor=actor, action=event, obj=wo, data={"number": wo.number, **data})


def _managers(entity_id: int, permission: str) -> list[int]:
    return [u.pk for u in entity_members(entity_id) if has_perm(u, permission, entity_id=entity_id)]


# ── Work order creation (A18) ────────────────────────────────────────────────────────────
def _check_equipment(entity_id: int, equipment_id) -> Equipment | None:
    if not equipment_id:
        return None
    eq = Equipment.objects.select_related("site").filter(pk=equipment_id, entity_id=entity_id).first()
    if eq is None:
        raise ValidationError({"equipment_id": [_("Choose an equipment of this entity.")]})
    if eq.is_scrapped:
        raise ValidationError({"equipment_id": [_("This equipment is scrapped.")]})          # RG04
    return eq


def _copy_task_list(wo: WorkOrder, task_list: TaskList | None) -> None:
    if task_list is None:
        return
    for step in task_list.steps.all():
        WorkOrderOperation.objects.create(entity_id=wo.entity_id, work_order=wo, order=step.order, label=step.label,
                                          mandatory=step.mandatory, expects_measure=step.expects_measure)


@transaction.atomic
def create_work_order(*, actor, entity_id: int, title: str, kind: str = K.CORRECTIVE, equipment_id=None,
                      description: str = "", priority: str = WorkOrder.Priority.NORMAL, due_on: dt.date | None = None,
                      task_list_id=None, stops_equipment: bool = False, unit_id: int | None = None,
                      plan: MaintenancePlan | None = None, system: bool = False) -> WorkOrder:
    """A18 — create a draft order (numbered P01, no gap); A12 calls it with `plan` and `system=True`."""
    ensure_enabled("maintenance", entity_id)
    eq = _check_equipment(entity_id, equipment_id)
    if not system:
        ensure_perm(actor, perms.PLAN, entity_id=entity_id, unit_id=unit_id or (eq.site.unit_id if eq else None))
    if unit_id and not Unit.objects.filter(pk=unit_id, entity_id=entity_id).exists():
        raise ValidationError({"unit_id": [_("Choose a unit of this entity.")]})
    task_list = TaskList.objects.filter(pk=task_list_id, entity_id=entity_id).first() if task_list_id else None
    if task_list_id and task_list is None:
        raise ValidationError({"task_list_id": [_("Choose a task list of this entity.")]})
    wo = WorkOrder(entity_id=entity_id, kind=kind, title=(title or "").strip(), description=description,
                   equipment=eq, location_id=eq.location_id if eq else None, priority=priority, due_on=due_on,
                   stops_equipment=stops_equipment, unit_id=unit_id, plan=plan,
                   created_by=_author(actor), updated_by=_author(actor))
    wo.number = _number(entity_id, "work_order")
    try:
        wo.full_clean(exclude=["entity", "created_by", "updated_by"])
    except ValidationError as e:
        raise ValidationError(e.message_dict) from None
    wo.save()
    _copy_task_list(wo, task_list)
    _log(wo, actor, events.WO_CREATED, system=system)
    events.emit(events.WO_CREATED, **events.wo_payload(wo, actor))
    return wo


@transaction.atomic
def update_work_order(*, actor, work_order: WorkOrder, changes: dict[str, Any]) -> WorkOrder:
    """Planning fields, editable until done."""
    wo = _locked(work_order)
    _require(wo, "update", actor)
    forbidden = sorted(set(changes) - set(PLANNING_FIELDS))
    if forbidden:
        raise ValidationError({f: [_("This field cannot be changed.")] for f in forbidden})
    for k, v in changes.items():
        setattr(wo, k, v)
    try:
        wo.full_clean(exclude=["entity", "created_by", "updated_by"])
    except ValidationError as e:
        raise ValidationError(e.message_dict) from None
    _save(wo, actor, [k.removesuffix("_id") if k == "unit_id" else k for k in changes])
    _log(wo, actor, "maintenance.work_order_updated", fields=sorted(changes))
    return wo


# ── Requests (A01–A03) ───────────────────────────────────────────────────────────────────
@transaction.atomic
def create_request(*, actor, entity_id: int, description: str, equipment_id=None, location_id=None,
                   urgency: str = MaintenanceRequest.Urgency.NORMAL,
                   detection: str = MaintenanceRequest.Detection.OPERATION) -> MaintenanceRequest:
    """A01 — anybody with `request` signals a failure. P09: equipment optional."""
    ensure_enabled("maintenance", entity_id)
    ensure_perm(actor, perms.REQUEST, entity_id=entity_id)
    eq = _check_equipment(entity_id, equipment_id)
    if eq is None and not conf.equipment_optional(entity_id):
        raise ValidationError({"equipment_id": [_("Choose the equipment concerned.")]})
    if not (description or "").strip():
        raise ValidationError({"description": [_("Describe the problem.")]})
    req = MaintenanceRequest(entity_id=entity_id, equipment=eq, location_id=location_id or (eq.location_id if eq
                             else None), description=description.strip(), urgency=urgency, detection=detection,
                             created_by=_author(actor), updated_by=_author(actor))
    req.number = _number(entity_id, "request")
    try:
        req.full_clean(exclude=["entity", "created_by", "updated_by"])
    except ValidationError as e:
        raise ValidationError(e.message_dict) from None
    req.save()
    audit.log(actor=actor, action=events.REQUEST_CREATED, obj=req, data={"number": req.number})
    events.emit(events.REQUEST_CREATED, id=str(req.id), entity_id=entity_id, number=req.number,
                recipient_ids=[u for u in _managers(entity_id, perms.TRIAGE) if u != getattr(actor, "pk", None)],
                title=_("New maintenance request %(n)s") % {"n": req.number},
                link=f"/maintenance/requests/{req.id}")
    return req


def _triage(actor, req: MaintenanceRequest) -> MaintenanceRequest:
    req = MaintenanceRequest.objects.select_for_update().select_related("equipment__site").get(pk=req.pk)
    if req.status != MaintenanceRequest.Status.NEW:
        raise InvalidTransition(req.status, "triage")                                         # RG08
    ensure_perm(actor, perms.TRIAGE, entity_id=req.entity_id,
                unit_id=req.equipment.site.unit_id if req.equipment_id else None)
    return req


@transaction.atomic
def accept_request(*, actor, request: MaintenanceRequest, title: str = "", technician_id: int | None = None,
                   planned_start: dt.datetime | None = None, due_on: dt.date | None = None) -> WorkOrder:
    """A03 — create the corrective order (priority from urgency, RG07); the request becomes converted."""
    req = _triage(actor, request)
    wo = create_work_order(actor=actor, entity_id=req.entity_id, kind=K.CORRECTIVE,
                           title=title or req.description[:200], description=req.description,
                           equipment_id=req.equipment_id, priority=URGENCY_TO_PRIORITY[req.urgency], due_on=due_on,
                           stops_equipment=req.urgency == MaintenanceRequest.Urgency.STOPPED, system=True)
    req.status, req.work_order, req.updated_by = MaintenanceRequest.Status.CONVERTED, wo, _author(actor)
    req.save(update_fields=["status", "work_order", "updated_by", "updated_at"])
    audit.log(actor=actor, action="maintenance.request_accepted", obj=req, data={"work_order": wo.number})
    if technician_id:
        wo = plan_work_order(actor=actor, work_order=wo, technician_id=technician_id,
                             planned_start=planned_start or timezone.now())
    return wo


@transaction.atomic
def reject_request(*, actor, request: MaintenanceRequest, reason: str) -> MaintenanceRequest:
    """A02 — reject with a reason; N02 to the requester."""
    req = _triage(actor, request)
    if not (reason or "").strip():
        raise ValidationError({"reason": [_("Give the reason for rejecting.")]})
    req.status, req.reject_reason, req.updated_by = MaintenanceRequest.Status.REJECTED, reason.strip(), _author(actor)
    req.save(update_fields=["status", "reject_reason", "updated_by", "updated_at"])
    audit.log(actor=actor, action=events.REQUEST_REJECTED, obj=req, data={"reason": req.reject_reason})
    events.emit(events.REQUEST_REJECTED, id=str(req.id), entity_id=req.entity_id, number=req.number,
                recipient_ids=[req.created_by_id] if req.created_by_id else [],
                title=_("Your maintenance request %(n)s was rejected") % {"n": req.number},
                link=f"/maintenance/requests/{req.id}")
    return req


# ── Planning and execution (A04–A08) ─────────────────────────────────────────────────────
@transaction.atomic
def plan_work_order(*, actor, work_order: WorkOrder, technician_id: int, planned_start: dt.datetime,
                    due_on: dt.date | None = None) -> WorkOrder:
    """A04 — technician and start date; N03; P08 creates one task per operation."""
    wo = _locked(work_order)
    _require(wo, "plan", actor)
    if not entity_members(wo.entity_id).filter(pk=technician_id).exists():
        raise ValidationError({"technician_id": [_("This person holds no position in this entity.")]})
    wo.technician_id, wo.planned_start, wo.status = technician_id, planned_start, S.PLANNED
    fields = ["technician", "planned_start", "status"]
    if due_on is not None:
        wo.due_on = due_on
        fields.append("due_on")
    _save(wo, actor, fields)
    _create_tasks(wo, actor)
    _log(wo, actor, events.WO_PLANNED, technician_id=technician_id)
    events.emit(events.WO_PLANNED, **events.wo_payload(
        wo, actor, recipient_ids=[technician_id],
        title=_("Work order %(n)s is assigned to you") % {"n": wo.number}))
    return wo


def _create_tasks(wo: WorkOrder, actor) -> None:
    """P08 — tasks (module 12, public service) for operations without one yet."""
    if not conf.create_tasks(wo.entity_id) or not is_enabled("tasks", wo.entity_id):
        return
    from modules.tasks.services.task import create_task
    for op in wo.operations.filter(task_id__isnull=True):
        task = create_task(actor=actor, entity_id=wo.entity_id, title=f"{wo.number} — {op.label}"[:200],
                           assignee_id=wo.technician_id, due_on=wo.due_on,
                           source=("maintenance.work_order", str(wo.id), wo.number), system=True)
        op.task_id = task.id
        op.save(update_fields=["task_id"])


@transaction.atomic
def start_work_order(*, actor, work_order: WorkOrder) -> WorkOrder:
    """A05 — RG09: an order that stops the equipment puts it down."""
    wo = _locked(work_order)
    _require(wo, "start", actor)
    if wo.equipment_id and wo.equipment.is_scrapped:
        raise InvalidTransition(wo.equipment.status, "start")                                 # RG04
    wo.status = S.IN_PROGRESS
    fields = ["status"]
    if wo.started_at is None:
        wo.started_at = timezone.now()
        fields.append("started_at")
    _save(wo, actor, fields)
    if wo.stops_equipment and wo.equipment_id and wo.equipment.status == Equipment.Status.IN_SERVICE:
        _equipment_status(wo.equipment, Equipment.Status.DOWN, wo.number, actor)
    _log(wo, actor, events.WO_STARTED)
    events.emit(events.WO_STARTED, **events.wo_payload(wo, actor))
    return wo


def _equipment_status(eq: Equipment, status: str, reason: str, actor) -> None:
    before = eq.status
    eq.status, eq.status_reason = status, reason
    eq.save(update_fields=["status", "status_reason", "updated_at"])
    events.emit(events.EQUIPMENT_STATUS_CHANGED, id=str(eq.id), entity_id=eq.entity_id, status=status,
                previous=before)


@transaction.atomic
def hold_work_order(*, actor, work_order: WorkOrder, reason: str) -> WorkOrder:
    """A07 — suspend with a reason (waiting for parts, access, contractor…)."""
    wo = _locked(work_order)
    _require(wo, "hold", actor)
    if not (reason or "").strip():
        raise ValidationError({"reason": [_("Give the reason for the suspension.")]})
    wo.status, wo.hold_reason = S.ON_HOLD, reason.strip()
    _save(wo, actor, ["status", "hold_reason"])
    _log(wo, actor, events.WO_HELD, reason=wo.hold_reason)
    events.emit(events.WO_HELD, **events.wo_payload(wo, actor))
    return wo


@transaction.atomic
def resume_work_order(*, actor, work_order: WorkOrder) -> WorkOrder:
    """A08 — resume."""
    wo = _locked(work_order)
    _require(wo, "resume", actor)
    wo.status, wo.hold_reason = S.IN_PROGRESS, ""
    _save(wo, actor, ["status", "hold_reason"])
    _log(wo, actor, events.WO_STARTED, resumed=True)
    events.emit(events.WO_STARTED, **events.wo_payload(wo, actor))
    return wo


# ── A06: operations, labour, parts (only while in progress) ─────────────────────────────
@transaction.atomic
def record_operation(*, actor, operation: WorkOrderOperation, done: bool, measure: str = "",
                     result_note: str = "") -> WorkOrderOperation:
    wo = _locked(operation.work_order)
    _require(wo, "record", actor)
    if done and operation.expects_measure and not measure.strip():
        raise ValidationError({"measure": [_("This operation expects a measure.")]})
    operation.done, operation.measure, operation.result_note = done, measure.strip(), result_note.strip()
    operation.done_at = timezone.now() if done else None
    operation.save(update_fields=["done", "measure", "result_note", "done_at", "updated_at"])
    if done and operation.task_id and is_enabled("tasks", wo.entity_id):
        from modules.tasks.models import Task
        from modules.tasks.services.task import complete_task
        task = Task.objects.filter(pk=operation.task_id, status__in=Task.OPEN).first()
        if task is not None:
            complete_task(task=task, actor=actor, system=True)
    return operation


@transaction.atomic
def add_operation(*, actor, work_order: WorkOrder, label: str, mandatory: bool = False) -> WorkOrderOperation:
    wo = _locked(work_order)
    if wo.status not in (S.DRAFT, S.PLANNED, S.IN_PROGRESS, S.ON_HOLD):
        raise InvalidTransition(wo.status, "add_operation")
    if not (set(wo_allowed_actions(actor, wo)) & {"update", "record"}):
        raise PermissionDenied(perms.EXECUTE)
    last = wo.operations.order_by("-order").values_list("order", flat=True).first() or 0
    return WorkOrderOperation.objects.create(entity_id=wo.entity_id, work_order=wo, order=last + 1,
                                             label=label.strip()[:300], mandatory=mandatory)


@transaction.atomic
def add_labor(*, actor, work_order: WorkOrder, minutes: int, technician_id: int | None = None,
              work_date: dt.date | None = None, hourly_rate: Decimal | None = None) -> LaborEntry:
    """RG10 — the rate is frozen at entry (given, else P04)."""
    wo = _locked(work_order)
    _require(wo, "record", actor)
    technician_id = technician_id or actor.pk
    if not entity_members(wo.entity_id).filter(pk=technician_id).exists():
        raise ValidationError({"technician_id": [_("This person holds no position in this entity.")]})
    if not minutes or int(minutes) <= 0:
        raise ValidationError({"minutes": [_("Enter a positive duration.")]})
    rate = conf.hourly_rate(wo.entity_id) if hourly_rate is None else Decimal(str(hourly_rate))
    return LaborEntry.objects.create(entity_id=wo.entity_id, work_order=wo, technician_id=technician_id,
                                     work_date=work_date or timezone.localdate(), minutes=int(minutes),
                                     hourly_rate=rate, created_by=_author(actor))


@transaction.atomic
def add_part_usage(*, actor, work_order: WorkOrder, part: SparePart, quantity: Decimal) -> PartUsage:
    """RG10 — unit cost frozen at entry. The stock add-on listens to work_order_completed."""
    wo = _locked(work_order)
    _require(wo, "record", actor)
    if part.entity_id != wo.entity_id or not part.is_active:
        raise ValidationError({"part_id": [_("Choose an active part of this entity.")]})
    quantity = Decimal(str(quantity))
    if quantity <= 0:
        raise ValidationError({"quantity": [_("Enter a positive quantity.")]})
    return PartUsage.objects.create(entity_id=wo.entity_id, work_order=wo, part=part, quantity=quantity,
                                    unit_cost=part.unit_cost, created_by=_author(actor))


# ── A09 complete, A10 validate, A11 reopen, A17 cancel ───────────────────────────────────
def _ref(model, entity_id: int, pk, field: str, errors: dict):
    if not pk:
        return None
    obj = model.objects.filter(pk=pk, entity_id=entity_id).first()
    if obj is None:
        errors[field] = [_("Choose a value of this entity's list.")]
    return obj


@transaction.atomic
def complete_work_order(*, actor, work_order: WorkOrder, report: str, failure_mode_id=None, failure_cause_id=None,
                        remedy_id=None, downtime_minutes: int | None = None, inspection_result: str = "",
                        certificate_ref: str = "") -> WorkOrder:
    """A09 — RG12 (failure codes, P06), RG13 (mandatory operations), RG14 (inspection result), RG09, RG11."""
    wo = _locked(work_order)
    _require(wo, "complete", actor)
    errors: dict[str, list[str]] = {}
    if not (report or "").strip():
        errors["report"] = [_("Write the intervention report.")]
    mode = _ref(FailureMode, wo.entity_id, failure_mode_id, "failure_mode_id", errors)
    cause = _ref(FailureCause, wo.entity_id, failure_cause_id, "failure_cause_id", errors)
    remedy = _ref(Remedy, wo.entity_id, remedy_id, "remedy_id", errors)
    if wo.kind == K.CORRECTIVE and conf.require_failure_codes(wo.entity_id):
        for field, value in (("failure_mode_id", failure_mode_id), ("failure_cause_id", failure_cause_id),
                             ("remedy_id", remedy_id)):
            if not value:
                errors.setdefault(field, [_("Required for a corrective order.")])
    if wo.operations.filter(mandatory=True, done=False).exists():
        errors["operations"] = [_("Some mandatory operations are not done.")]
    if wo.kind == K.REGULATORY:
        if inspection_result not in WorkOrder.InspectionResult.values:
            errors["inspection_result"] = [_("Give the result of the inspection.")]
        if not (certificate_ref or "").strip():
            errors["certificate_ref"] = [_("Give the certificate or report number.")]
    if downtime_minutes is not None and int(downtime_minutes) < 0:
        errors["downtime_minutes"] = [_("Enter a positive duration.")]
    if errors:
        raise ValidationError(errors)
    now = timezone.now()
    if downtime_minutes is None and wo.stops_equipment and wo.started_at:
        downtime_minutes = int((now - wo.started_at).total_seconds() // 60)
    wo.report, wo.failure_mode, wo.failure_cause, wo.remedy = report.strip(), mode, cause, remedy
    wo.downtime_minutes, wo.inspection_result, wo.certificate_ref = downtime_minutes, inspection_result, \
        certificate_ref.strip()
    wo.finished_at, wo.status = now, S.DONE
    fields = ["report", "failure_mode", "failure_cause", "remedy", "downtime_minutes", "inspection_result",
              "certificate_ref", "finished_at", "status"]
    if not conf.validation_required(wo.entity_id):
        wo.status, wo.validated_at = S.VALIDATED, now
        fields.append("validated_at")
    _save(wo, actor, fields)
    eq = wo.equipment
    if eq is not None and eq.status == Equipment.Status.DOWN and not eq.work_orders.filter(
            status__in=(S.IN_PROGRESS, S.ON_HOLD), stops_equipment=True).exclude(pk=wo.pk).exists():
        _equipment_status(eq, Equipment.Status.IN_SERVICE, "", actor)                         # RG09
    if wo.plan_id:
        _plan_done(wo.plan, on=now.date())                                                    # A13, RG11
    _log(wo, actor, events.WO_COMPLETED)
    events.emit(events.WO_COMPLETED, **events.wo_payload(wo, actor))
    if wo.status == S.VALIDATED:
        events.emit(events.WO_VALIDATED, **events.wo_payload(wo, actor, automatic=True))
    return wo


def _plan_done(plan: MaintenancePlan, *, on: dt.date) -> None:
    plan = MaintenancePlan.objects.select_for_update().get(pk=plan.pk)
    plan.last_done_on = on
    if plan.meter_id:
        plan.meter.refresh_from_db()
        plan.last_done_value = plan.meter.current_value
    plan.next_due_on = compute_next_due(plan)
    plan.save(update_fields=["last_done_on", "last_done_value", "next_due_on", "updated_at"])


@transaction.atomic
def validate_work_order(*, actor, work_order: WorkOrder) -> WorkOrder:
    """A10 — RG15: the validator did not work on the order."""
    wo = _locked(work_order)
    _require(wo, "validate", actor)
    wo.status, wo.validated_by, wo.validated_at = S.VALIDATED, actor, timezone.now()
    _save(wo, actor, ["status", "validated_by", "validated_at"])
    _log(wo, actor, events.WO_VALIDATED)
    events.emit(events.WO_VALIDATED, **events.wo_payload(wo, actor))
    return wo


@transaction.atomic
def reopen_work_order(*, actor, work_order: WorkOrder, reason: str) -> WorkOrder:
    """A11 — back to in progress with a reason."""
    wo = _locked(work_order)
    _require(wo, "reopen", actor)
    if not (reason or "").strip():
        raise ValidationError({"reason": [_("Give the reason for reopening.")]})
    wo.status, wo.reopen_reason, wo.finished_at = S.IN_PROGRESS, reason.strip(), None
    _save(wo, actor, ["status", "reopen_reason", "finished_at"])
    _log(wo, actor, events.WO_REOPENED, reason=wo.reopen_reason)
    events.emit(events.WO_REOPENED, **events.wo_payload(wo, actor))
    return wo


@transaction.atomic
def cancel_work_order(*, actor, work_order: WorkOrder, reason: str) -> WorkOrder:
    """A17 — from draft, planned or on hold, with a reason; never deleted."""
    wo = _locked(work_order)
    _require(wo, "cancel", actor)
    if not (reason or "").strip():
        raise ValidationError({"reason": [_("Give the reason for cancelling.")]})
    wo.status, wo.cancel_reason = S.CANCELLED, reason.strip()
    _save(wo, actor, ["status", "cancel_reason"])
    eq = wo.equipment
    if eq is not None and eq.status == Equipment.Status.DOWN and wo.stops_equipment and not eq.work_orders.filter(
            status__in=(S.IN_PROGRESS, S.ON_HOLD), stops_equipment=True).exclude(pk=wo.pk).exists():
        _equipment_status(eq, Equipment.Status.IN_SERVICE, "", actor)
    _log(wo, actor, events.WO_CANCELLED, reason=wo.cancel_reason)
    events.emit(events.WO_CANCELLED, **events.wo_payload(wo, actor))
    return wo


# ── Plans (F14) and generation (A12) ─────────────────────────────────────────────────────
def compute_next_due(plan: MaintenancePlan) -> dt.date | None:
    """RG11 — calendar due date = last done (or creation) + interval."""
    if not plan.uses_calendar or not plan.interval_days:
        return None
    base = plan.last_done_on or timezone.localdate()
    return base + dt.timedelta(days=plan.interval_days)


@transaction.atomic
def save_plan(*, actor, entity_id: int, name: str, equipment_id, kind: str = MaintenancePlan.Kind.PREVENTIVE,
              trigger: str = MaintenancePlan.Trigger.CALENDAR, interval_days: int | None = None, meter_id=None,
              interval_value: Decimal | None = None, task_list_id=None, lead_days: int | None = None,
              stops_equipment: bool = False, inspection_body: str = "", last_done_on: dt.date | None = None,
              plan: MaintenancePlan | None = None) -> MaintenancePlan:
    """F14 — create or edit a plan; the next due date is recomputed."""
    eq = _check_equipment(entity_id, equipment_id)
    if eq is None:
        raise ValidationError({"equipment_id": [_("Choose the equipment.")]})
    ensure_perm(actor, perms.MANAGE_ASSETS, entity_id=entity_id, unit_id=eq.site.unit_id)
    errors: dict[str, list[str]] = {}
    if trigger in ("calendar", "both") and not interval_days:
        errors["interval_days"] = [_("Give the interval in days.")]
    if trigger in ("meter", "both"):
        if not meter_id or not eq.meters.filter(pk=meter_id).exists():
            errors["meter_id"] = [_("Choose a meter of this equipment.")]
        if not interval_value or Decimal(str(interval_value)) <= 0:
            errors["interval_value"] = [_("Give the meter interval.")]
    if errors:
        raise ValidationError(errors)
    plan = plan or MaintenancePlan(entity_id=entity_id, created_by=_author(actor))
    values = {"name": name, "kind": kind, "equipment": eq, "trigger": trigger, "interval_days": interval_days,
              "meter_id": meter_id if trigger != "calendar" else None, "interval_value": interval_value,
              "task_list_id": task_list_id, "lead_days": lead_days, "stops_equipment": stops_equipment,
              "inspection_body": inspection_body, "updated_by": _author(actor)}
    for k, v in values.items():
        setattr(plan, k, v)
    if last_done_on is not None:
        plan.last_done_on = last_done_on
    if plan.meter_id and plan.last_done_value is None:
        plan.last_done_value = plan.meter.current_value
    plan.next_due_on = compute_next_due(plan)
    try:
        plan.full_clean(exclude=["entity", "created_by", "updated_by"])
    except ValidationError as e:
        raise ValidationError(e.message_dict) from None
    plan.save()
    audit.log(actor=actor, action="maintenance.plan_saved", obj=plan, data={"name": plan.name})
    return plan


def is_due(plan: MaintenancePlan, today: dt.date, lead: int) -> bool:
    if plan.uses_calendar and plan.next_due_on and plan.next_due_on - dt.timedelta(days=lead) <= today:
        return True
    threshold = plan.next_due_value
    return bool(plan.uses_meter and threshold is not None and plan.meter and plan.meter.current_value >= threshold)


def generate_due_preventive(*, entity_id: int | None = None, meter_id=None,
                            today: dt.date | None = None) -> list[WorkOrder]:
    """A12 — one order per due active plan, never two open for the same plan (RG16)."""
    today = today or timezone.localdate()
    plans = MaintenancePlan.objects.filter(is_active=True).select_related("equipment", "meter", "task_list")
    if entity_id:
        plans = plans.filter(entity_id=entity_id)
    if meter_id:
        plans = plans.filter(meter_id=meter_id)
    created: list[WorkOrder] = []
    for plan in plans:
        if not is_enabled("maintenance", plan.entity_id) or plan.equipment.is_scrapped:
            continue
        lead = plan.lead_days if plan.lead_days is not None else conf.lead_days(plan.entity_id)
        if not is_due(plan, today, lead):
            continue
        with transaction.atomic():
            MaintenancePlan.objects.select_for_update().get(pk=plan.pk)
            if plan.work_orders.filter(Q(status__in=WorkOrder.OPEN)).exists():
                continue
            wo = create_work_order(actor=None, entity_id=plan.entity_id, title=plan.name,
                                   kind=K.REGULATORY if plan.kind == MaintenancePlan.Kind.REGULATORY else K.PREVENTIVE,
                                   equipment_id=plan.equipment_id, due_on=plan.next_due_on or today,
                                   task_list_id=plan.task_list_id, stops_equipment=plan.stops_equipment,
                                   plan=plan, system=True)
            if plan.inspection_body:
                wo.contractor = plan.inspection_body
                wo.save(update_fields=["contractor"])
            events.emit(events.PREVENTIVE_GENERATED, **events.wo_payload(
                wo, None, recipient_ids=_managers(plan.entity_id, perms.PLAN),
                title=_("Preventive work order %(n)s generated") % {"n": wo.number}))
            created.append(wo)
    logger.info("preventive generation: %s order(s)", len(created))
    return created


# ── Work order sheet (PDF, module 121) ─────────────────────────────────────────────────────
def work_order_pdf(*, wo: WorkOrder) -> bytes:
    """Printable work order: what to do, where, checklist with boxes, parts and time, signatures."""
    from modules.documents.services import render_pdf

    d = lambda v: v.strftime("%d/%m/%Y") if v else "—"  # noqa: E731
    eq = wo.equipment
    lines = [
        _("Work order %(n)s — %(k)s, priority %(p)s") % {"n": wo.number, "k": wo.get_kind_display(),
                                                         "p": wo.get_priority_display()},
        _("Status: %(s)s") % {"s": wo.get_status_display()},
        _("Equipment: %(e)s") % {"e": f"{eq.code} {eq.name} ({eq.site.name})" if eq else "—"},
        _("Due on: %(d)s · Technician: %(t)s") % {"d": d(wo.due_on),
                                                   "t": wo.technician.get_full_name() or wo.technician.get_username()
                                                   if wo.technician_id else "—"},
        "", wo.title, wo.description or "", "", _("Operations"),
    ]
    for op in wo.operations.all():
        box = "[x]" if op.done else "[  ]"
        extra = f" — {op.measure}" if op.measure else (" — ______" if op.expects_measure else "")
        lines.append(f"{box} {op.order}. {op.label}{extra}")
    if not wo.operations.exists():
        lines.append("[  ] ______________________________________________")
    parts = list(wo.part_usages.select_related("part"))
    if parts:
        lines += ["", _("Spare parts")] + [f"- {u.part.code} {u.part.name} × {u.quantity:g} {u.part.unit}"
                                          for u in parts]
    labor = list(wo.labor.select_related("technician"))
    if labor:
        lines += ["", _("Time spent")] + [f"- {d(x.work_date)} {x.technician.get_username()} : {x.minutes} min"
                                         for x in labor]
    if wo.report:
        lines += ["", _("Report"), wo.report]
    lines += ["", _("Downtime (min): %(m)s") % {"m": wo.downtime_minutes if wo.downtime_minutes is not None
                                                 else "______"},
              "", _("Technician signature: ____________________    Requester / manager: ____________________")]
    return render_pdf(entity_id=wo.entity_id, body="\n".join(lines), title=_("Work order %(n)s") % {"n": wo.number})
