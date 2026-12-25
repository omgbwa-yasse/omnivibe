"""Business rules of module 16 Workflows (docs/02-fonctionnalites.md, RG01–RG20).

Public interface for the other modules (declared in the manifest):
    start(entity_id=, code=, subject=, actor=, data=, source=(type, id, label)) -> WorkflowInstance
    my_tasks(user) -> queryset of the step tasks the user may decide now
"""
from __future__ import annotations

import datetime as dt
import hashlib
import secrets
import threading
from decimal import Decimal, InvalidOperation
from typing import Any

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.models import Assignment, Unit
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import emit, payload, require

from .models import (
    ChecklistItem,
    Delegation,
    ExternalToken,
    Holiday,
    InstanceEvent,
    InstanceItem,
    Signature,
    StepTask,
    Trigger,
    TriggerRun,
    TriggerVersion,
    Watcher,
    WorkCalendar,
    WorkflowDefinition,
    WorkflowInstance,
    WorkflowStep,
    WorkflowTransition,
)

M = "workflows"
P = "workflows."
FIELD_TYPES = {"text", "textarea", "integer", "decimal", "date", "boolean", "choice", "email"}
OPS = {"eq", "ne", "gt", "gte", "lt", "lte", "in", "contains", "empty", "filled"}


def setting(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


def journal(instance: WorkflowInstance, action: str, user=None, message: str = "", task: StepTask | None = None):
    InstanceEvent.objects.create(entity_id=instance.entity_id, instance=instance, task=task,
                                 user=user if getattr(user, "is_authenticated", False) else None,
                                 action=action, message=message[:4000])


# ── RG07 Working days ─────────────────────────────────────────────────────────────────────────
def add_working_days(entity_id: int, start: dt.date, days: int) -> dt.date:
    """RG07: `days` working days after `start`, skipping the calendar's weekend days and holidays."""
    cal = WorkCalendar.objects.filter(entity_id=entity_id, is_default=True).first()
    off = {int(x) for x in (cal.weekend_days if cal else "5,6").split(",") if x.strip().isdigit()}
    holidays = set(Holiday.objects.filter(calendar=cal).values_list("date", flat=True)) if cal else set()
    d, left = start, max(int(days or 0), 0)
    while left:
        d += dt.timedelta(days=1)
        if d.weekday() not in off and d not in holidays:
            left -= 1
    return d


# ── RG08 / RG16 Conditions ────────────────────────────────────────────────────────────────────
def _num(v):
    try:
        return Decimal(str(v))
    except (InvalidOperation, ValueError, TypeError):
        return None


def _get(data: dict, path: str):
    cur: Any = data
    for part in str(path).split("."):
        if not isinstance(cur, dict):
            return None
        cur = cur.get(part)
    return cur


def check(cond: dict, data: dict) -> bool:
    """One condition {field, op, value} on a dict (dotted paths allowed)."""
    op, want, got = cond.get("op", "eq"), cond.get("value"), _get(data, cond.get("field", ""))
    if op == "empty":
        return got in (None, "", [], {})
    if op == "filled":
        return got not in (None, "", [], {})
    if op in ("gt", "gte", "lt", "lte"):
        a, b = _num(got), _num(want)
        if a is None or b is None:
            a, b = str(got or ""), str(want or "")
        return {"gt": a > b, "gte": a >= b, "lt": a < b, "lte": a <= b}[op]
    if op == "in":
        return str(got) in [str(x) for x in (want if isinstance(want, list) else str(want).split(","))]
    if op == "contains":
        return str(want).lower() in str(got or "").lower() if not isinstance(got, list) else want in got
    same = _num(got) == _num(want) if _num(got) is not None and _num(want) is not None else str(got) == str(want)
    return same if op == "eq" else not same


def holds(conds: list, data: dict, mode: str = "all") -> bool:
    if not conds:
        return True
    results = [check(c, data) for c in conds]
    return all(results) if mode == "all" else any(results)


def validate_conditions(conds, field: str = "condition") -> None:
    require(isinstance(conds, list), "RG08", _("A condition list is expected."), field)
    for c in conds:
        require(isinstance(c, dict) and c.get("field") and c.get("op", "eq") in OPS, "RG08",
                _("Each condition needs a field and a known operator (eq, ne, gt, gte, lt, lte, in, contains, "
                  "empty, filled)."), field)


# ── SD02 Definitions ───────────────────────────────────────────────────────────────────────────
def validate_form_schema(schema) -> None:
    require(isinstance(schema, list), "RG03", _("The form is a list of fields."), "form_schema")
    names = set()
    for f in schema:
        require(isinstance(f, dict) and f.get("name") and f.get("type", "text") in FIELD_TYPES, "RG03",
                _("Each form field needs a name and a known type (%(types)s).") % {"types": ", ".join(
                    sorted(FIELD_TYPES))}, "form_schema")
        require(f["name"] not in names, "RG03", _("Two form fields have the same name: %(n)s.") % {"n": f["name"]},
                "form_schema")
        names.add(f["name"])
        if f.get("type") == "choice":
            require(bool(f.get("options")), "RG03", _("A choice field lists its options."), "form_schema")


def validate_definition(d: WorkflowDefinition) -> None:
    """RG02: a published or retired version is frozen; change it through a new version."""
    if d.pk:
        old = WorkflowDefinition.objects.get(pk=d.pk)
        require(old.status == "draft", "RG02",
                _("A published circuit cannot change: create a new version."), "__all__")
    validate_form_schema(d.form_schema)


def _draft_definition(definition: WorkflowDefinition) -> None:
    require(definition.status == "draft", "RG02", _("A published circuit cannot change: create a new version."))


def validate_step(step: WorkflowStep) -> None:
    _draft_definition(step.definition)
    a = step.assignment
    require(a != "user" or step.assignee_user_id, "RG06", _("Choose the person who acts."), "assignee_user_id")
    require(a != "unit" or step.assignee_unit_id, "RG06", _("Choose the unit that acts."), "assignee_unit_id")
    require(a != "position" or step.assignee_position_id, "RG06", _("Choose the position that acts."),
            "assignee_position_id")
    require(a != "external" or step.external_email, "RG06", _("Give the external person's e-mail."),
            "external_email")
    require(step.kind != "signature" or a not in ("external", "unit"), "RG10",
            _("A signature is given by a named person or a position."), "assignment")
    if step.assignee_unit_id:
        require(Unit.objects.filter(pk=step.assignee_unit_id, entity_id=step.entity_id).exists(), "RG06",
                _("The unit belongs to another entity."), "assignee_unit_id")
    for c in step.checklist or []:
        require(isinstance(c, dict) and c.get("label"), "RG09", _("Each checklist item has a label."), "checklist")


def validate_transition(t: WorkflowTransition) -> None:
    _draft_definition(t.definition)
    require(t.source.definition_id == t.definition_id and (t.target is None or t.target.definition_id ==
            t.definition_id), "RG08", _("Both steps belong to the same circuit."), "source_id")
    require(t.target_id != t.source_id, "RG08", _("A step cannot lead to itself."), "target_id")
    validate_conditions(t.condition)


def guard_publish(d: WorkflowDefinition, actor, data) -> None:
    """RG01: at least one step; contiguous order; each named exit leads somewhere valid."""
    steps = list(d.steps.order_by("order"))
    require(bool(steps), "RG01", _("Add at least one step before publishing."))
    require([s.order for s in steps] == list(range(1, len(steps) + 1)), "RG01",
            _("Number the steps 1, 2, 3… without gap."))
    for s in steps:
        validate_step(s)
    validate_form_schema(d.form_schema)


def effect_publish(d: WorkflowDefinition, actor, data) -> None:
    """RG02: publishing a version retires the previous published one of the same code."""
    for old in WorkflowDefinition.objects.filter(entity_id=d.entity_id, code=d.code, status="published").exclude(
            pk=d.pk):
        old.status, old.retired_at = "retired", timezone.now()
        old.status_reason = _("Replaced by version %(v)s") % {"v": d.version}
        old.save(update_fields=["status", "retired_at", "status_reason"])


@transaction.atomic
def new_version(d: WorkflowDefinition, actor, data=None) -> WorkflowDefinition:
    """F02: copy a published circuit (steps, transitions) as draft version N+1."""
    ensure_perm(actor, f"{M}.manage_definition", entity_id=d.entity_id)
    require(not WorkflowDefinition.objects.filter(entity_id=d.entity_id, code=d.code, status="draft").exists(),
            "RG02", _("A draft version of this circuit already exists."))
    last = WorkflowDefinition.objects.filter(entity_id=d.entity_id, code=d.code).order_by("-version").first()
    units = list(d.allowed_units.all())
    steps = list(d.steps.all())
    trans = list(d.transitions.all())
    new = WorkflowDefinition.objects.get(pk=d.pk)
    new.pk, new.status, new.published_at, new.retired_at, new.status_reason = None, "draft", None, None, ""
    new.version, new.previous, new.created_by = last.version + 1, d, actor
    new.save()
    new.allowed_units.set(units)
    mapping = {}
    for s in steps:
        old_id = s.pk
        s.pk, s.definition = None, new
        s.save()
        mapping[old_id] = s
    for t in trans:
        t.pk, t.definition = None, new
        t.source = mapping[t.source_id]
        t.target = mapping.get(t.target_id) if t.target_id else None
        t.save()
    audit.log(actor=actor, action="new_version", obj=new, data={"from": d.version, "to": new.version})
    return new


# ── SD03 Requests ──────────────────────────────────────────────────────────────────────────────
def check_data(definition: WorkflowDefinition, data: dict) -> None:
    """RG04: values match the circuit's form (required fields, types, options)."""
    require(isinstance(data, dict), "RG04", _("The form values are an object."), "data")
    for f in definition.form_schema or []:
        v, name, kind = data.get(f["name"]), f["name"], f.get("type", "text")
        if v in (None, ""):
            require(not f.get("required"), "RG04", _("%(f)s is required.") % {"f": f.get("label") or name}, "data")
            continue
        ok = True
        if kind == "integer":
            ok = str(v).lstrip("-").isdigit()
        elif kind == "decimal":
            ok = _num(v) is not None
        elif kind == "date":
            try:
                dt.date.fromisoformat(str(v))
            except ValueError:
                ok = False
        elif kind == "boolean":
            ok = isinstance(v, bool) or str(v).lower() in ("true", "false", "1", "0")
        elif kind == "choice":
            ok = str(v) in [str(o.get("value", o) if isinstance(o, dict) else o) for o in f.get("options", [])]
        elif kind == "email":
            ok = "@" in str(v)
        require(ok, "RG04", _("%(f)s: unexpected value.") % {"f": f.get("label") or name}, "data")


def user_units(user, entity_id: int) -> list[int]:
    today = timezone.localdate()
    return list(Assignment.objects.filter(user=user, position__unit__entity_id=entity_id, starts_on__lte=today).filter(
        Q(ends_on__isnull=True) | Q(ends_on__gte=today)).values_list("position__unit_id", flat=True))


def validate_instance(i: WorkflowInstance) -> None:
    d = i.definition
    require(d.entity_id == i.entity_id, "RG03", _("The circuit belongs to another entity."), "definition_id")
    if i.pk:
        old = WorkflowInstance.objects.get(pk=i.pk)
        require(old.status == "draft", "RG04", _("A submitted request cannot change."))
    require(d.status == "published", "RG03", _("Only a published circuit can receive requests."), "definition_id")
    check_data(d, i.data or {})


def guard_submit(i: WorkflowInstance, actor, data) -> None:
    validate_instance(i)
    d = i.definition
    if d.visibility == "units":
        allowed = set(d.allowed_units.values_list("pk", flat=True))
        mine = set(user_units(actor, i.entity_id)) | ({i.requester_unit_id} if i.requester_unit_id else set())
        require(bool(allowed & mine), "RG03", _("This circuit is reserved to other units."))
    require(d.steps.exists(), "RG01", _("The circuit has no step."))


def effect_submit(i: WorkflowInstance, actor, data) -> None:
    i.requester = i.requester or actor
    if not i.requester_unit_id:
        units = user_units(actor, i.entity_id)
        i.requester_unit_id = units[0] if units else None
    today = timezone.localdate()
    i.due_on = add_working_days(i.entity_id, today, i.definition.sla_days) if i.definition.sla_days else None
    i.save(update_fields=["requester", "requester_unit", "due_on"])
    if i.requester_id:
        Watcher.objects.get_or_create(entity_id=i.entity_id, instance=i, user=i.requester)
    journal(i, "submitted", actor, i.subject)
    first = i.definition.steps.order_by("order").first()
    open_task(i, first, actor)


def effect_cancel(i: WorkflowInstance, actor, data) -> None:
    """RG12: cancelling closes every waiting step."""
    i.tasks.filter(status="pending").update(status="cancelled", decided_at=timezone.now())
    i.current_step = None
    i.save(update_fields=["current_step"])
    journal(i, "cancelled", actor, (data or {}).get("reason", ""))


def guard_cancel(i: WorkflowInstance, actor, data) -> None:
    """RG12: only the requester, or someone who sees every request, cancels."""
    from omni.core.permissions import has_perm
    require(i.requester_id in (None, actor.pk) or has_perm(actor, f"{M}.view_all", entity_id=i.entity_id),
            "RG12", _("Only the requester cancels a request."))


def active_delegation(user_id: int, entity_id: int, definition: WorkflowDefinition, on: dt.date):
    return Delegation.objects.filter(entity_id=entity_id, delegator_id=user_id, is_active=True, starts_on__lte=on,
                                     ends_on__gte=on).filter(Q(definition__isnull=True) | Q(
                                         definition__code=definition.code)).first()


def _assignee(i: WorkflowInstance, step: WorkflowStep) -> tuple[int | None, int | None]:
    """RG06: who acts — a person, a unit (any member), the holder of a position, the requester, the unit above."""
    a = step.assignment
    if a == "user":
        return step.assignee_user_id, None
    if a == "unit":
        return None, step.assignee_unit_id
    if a == "requester":
        return i.requester_id, None
    if a == "manager":
        unit = Unit.objects.filter(pk=i.requester_unit_id).first()
        return None, (unit.parent_id or unit.pk) if unit else None
    if a == "position":
        today = timezone.localdate()
        holder = Assignment.objects.filter(position_id=step.assignee_position_id, starts_on__lte=today).filter(
            Q(ends_on__isnull=True) | Q(ends_on__gte=today)).order_by("-kind", "starts_on").first()
        return (holder.user_id if holder else None), None
    return None, None


def open_task(i: WorkflowInstance, step: WorkflowStep, actor) -> StepTask:
    """Create the step's task: assignee (with delegation), due date, checklist, signature, external link."""
    today = timezone.localdate()
    user_id, unit_id = _assignee(i, step)
    acting_for = None
    if user_id and step.allow_delegation:
        dlg = active_delegation(user_id, i.entity_id, i.definition, today)
        if dlg:
            acting_for, user_id = user_id, dlg.delegate_id
    days = step.due_days if step.due_days is not None else setting("default_due_days", i.entity_id)
    task = StepTask.objects.create(
        entity_id=i.entity_id, instance=i, step=step, order=step.order, assignee_user_id=user_id,
        assignee_unit_id=unit_id, acting_for_id=acting_for, external_email=step.external_email,
        due_on=add_working_days(i.entity_id, today, days) if days else None)
    for c in step.checklist or []:
        ChecklistItem.objects.create(entity_id=i.entity_id, task=task, label=c["label"][:200],
                                     is_required=bool(c.get("required", True)))
    if step.kind == "signature" and user_id:
        Signature.objects.create(entity_id=i.entity_id, task=task, signer_id=user_id)
    i.current_step = task
    i.status = "in_progress"
    i.save(update_fields=["current_step", "status"])
    who = f" ({_('delegation')})" if acting_for else ""
    journal(i, "step_opened", actor, f"{step.name}{who}", task)
    emit(P + "step.activated", payload(i, actor, task_id=task.pk, step=step.key, assignee_id=user_id,
                                       unit_id=unit_id))
    _reminder_task(i, task, actor)
    if step.kind == "notice":
        _close(task, "done", None, "", actor)
    return task


def _reminder_task(i: WorkflowInstance, task: StepTask, actor) -> None:
    """A task in module 12 for the person who acts (if module 12 is on)."""
    from omni.core.activation import is_enabled
    if not task.assignee_user_id or not is_enabled("tasks", i.entity_id):
        return
    try:
        from modules.tasks.services.task import create_task
        t = create_task(actor=actor, entity_id=i.entity_id, title=f"{task.step.name} — {i.subject}"[:200],
                        due_on=task.due_on, assignee_id=task.assignee_user_id,
                        source=("workflows.instance", str(i.pk), (i.number or i.subject)[:200]), system=True)
        task.reminder_task_id = str(t.pk)
        task.save(update_fields=["reminder_task_id"])
    except Exception:                                  # noqa: BLE001 — a reminder never blocks the circuit
        pass


def can_decide(task: StepTask, user) -> bool:
    """RG06: the assignee, a member of the assigned unit, or the delegate."""
    if task.assignee_user_id:
        return task.assignee_user_id == user.pk
    if task.assignee_unit_id:
        return task.assignee_unit_id in user_units(user, task.entity_id)
    return False


def my_tasks(user):
    """Waiting tasks the user may decide now (interface)."""
    units = list(Assignment.objects.filter(user=user).values_list("position__unit_id", flat=True))
    return StepTask.objects.filter(status="pending").filter(
        Q(assignee_user=user) | Q(assignee_user__isnull=True, assignee_unit_id__in=units)).select_related(
        "instance", "step")


def _route(task: StepTask, outcome: str, actor) -> None:
    """RG08: first exit of the outcome whose condition holds, else the default exit, else the next step
    (on approval) or the end (on rejection)."""
    i = task.instance
    exits = list(WorkflowTransition.objects.filter(source=task.step, outcome=outcome).order_by("order", "id"))
    chosen = next((t for t in exits if not t.is_default and t.condition and holds(t.condition, i.data or {})), None)
    chosen = chosen or next((t for t in exits if t.is_default or not t.condition), None)
    if chosen:
        target = chosen.target
        if chosen.name:
            journal(i, "route", actor, chosen.name, task)
    elif outcome in ("approved", "done"):
        target = i.definition.steps.filter(order__gt=task.step.order).order_by("order").first()
    else:
        target = None
    if target is not None:
        open_task(i, target, actor)
        return
    final = "rejected" if outcome == "rejected" else "approved"
    i.status, i.decided_at, i.current_step = final, timezone.now(), None
    i.save(update_fields=["status", "decided_at", "current_step"])
    journal(i, final, actor, task.comment)
    audit.log(actor=actor, action=final, obj=i, data={"step": task.step.key})
    emit(P + ("instance.approved" if final == "approved" else "instance.rejected"), payload(i, actor))


def _close(task: StepTask, status: str, actor_user, comment: str, actor) -> StepTask:
    task.status, task.decided_at, task.comment = status, timezone.now(), comment
    task.decided_by = actor_user
    task.save(update_fields=["status", "decided_at", "comment", "decided_by"])
    journal(task.instance, f"step_{status}", actor_user, comment, task)
    if task.reminder_task_id:
        try:
            from modules.tasks.models import Task
            from modules.tasks.services.task import complete_task
            t = Task.objects.filter(pk=task.reminder_task_id).first()
            if t and t.is_open:
                complete_task(task=t, actor=actor, system=True)
        except Exception:                              # noqa: BLE001
            pass
    emit(P + "step.decided", payload(task.instance, actor, task_id=task.pk, step=task.step.key, decision=status))
    _route(task, "rejected" if status == "rejected" else "approved", actor)
    return task


@transaction.atomic
def decide(task: StepTask, actor, data: dict | None = None, *, decision: str = "approved") -> StepTask:
    """F06: approve / reject / mark done the waiting step (RG05, RG06, RG09, RG10, RG11)."""
    data = data or {}
    task = StepTask.objects.select_for_update().get(pk=task.pk)
    ensure_perm(actor, f"{M}.approve", entity_id=task.entity_id)
    require(task.status == "pending" and task.instance.status == "in_progress", "RG06",
            _("This step is no longer waiting for a decision."))
    require(can_decide(task, actor), "RG06", _("This step is assigned to someone else."))
    require(task.instance.requester_id != actor.pk or setting("allow_self_approval", task.entity_id), "RG05",
            _("The requester never decides their own request."))
    comment = str(data.get("comment", "")).strip()
    if decision == "rejected":
        require(bool(comment) or not setting("reject_needs_comment", task.entity_id), "RG11",
                _("Explain the rejection."), "comment")
        return _close(task, "rejected", actor, comment, actor)
    require(not task.checklist.filter(is_required=True, is_done=False).exists(), "RG09",
            _("Tick every required item of the checklist first."))
    if task.step.kind == "signature":
        require(task.signatures.filter(status="signed").exists(), "RG10", _("Sign before approving."))
    return _close(task, "done" if task.step.kind == "task" else "approved", actor, comment, actor)


def approve(task, actor, data):
    return decide(task, actor, data, decision="approved")


def reject(task, actor, data):
    return decide(task, actor, data, decision="rejected")


@transaction.atomic
def reassign(task: StepTask, actor, data: dict) -> StepTask:
    """F07: hand a waiting step to another person (circuit manager), journaled."""
    ensure_perm(actor, f"{M}.manage_definition", entity_id=task.entity_id)
    require(task.status == "pending", "RG06", _("This step is no longer waiting for a decision."))
    from django.contrib.auth import get_user_model
    user = get_user_model().objects.filter(pk=data.get("user_id"), is_active=True).first()
    require(user is not None, "RG06", _("Choose an active person."), "user_id")
    task.assignee_user, task.assignee_unit = user, None
    task.save(update_fields=["assignee_user", "assignee_unit"])
    journal(task.instance, "reassigned", actor, str(user), task)
    return task


@transaction.atomic
def tick(item: ChecklistItem, actor, data=None) -> ChecklistItem:
    require(item.task.status == "pending", "RG09", _("This step is closed."))
    require(can_decide(item.task, actor), "RG06", _("This step is assigned to someone else."))
    item.is_done = not item.is_done
    item.done_by, item.done_at = (actor, timezone.now()) if item.is_done else (None, None)
    item.save(update_fields=["is_done", "done_by", "done_at"])
    return item


def pieces_digest(instance: WorkflowInstance) -> str:
    parts = sorted(f"{x.name}:{x.version}:{x.sha256 or x.url or x.note}" for x in instance.items.filter(
        is_current=True))
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


@transaction.atomic
def sign(sig: Signature, actor, data: dict | None = None) -> Signature:
    """RG10 (T8): the signer signs the current pieces; the digest proves what was signed."""
    require(sig.signer_id == actor.pk, "RG10", _("Only the expected signer signs."))
    require(sig.status == "pending" and sig.task.status == "pending", "RG10", _("This signature is closed."))
    sig.status, sig.decided_at = "signed", timezone.now()
    sig.digest, sig.comment = pieces_digest(sig.task.instance), str((data or {}).get("comment", ""))[:500]
    sig.save(update_fields=["status", "decided_at", "digest", "comment"])
    journal(sig.task.instance, "signed", actor, sig.digest, sig.task)
    emit(P + "step.signed", payload(sig.task.instance, actor, task_id=sig.task_id))
    return sig


@transaction.atomic
def refuse_signature(sig: Signature, actor, data: dict) -> Signature:
    require(sig.signer_id == actor.pk and sig.status == "pending", "RG10", _("Only the expected signer decides."))
    reason = str((data or {}).get("comment", "")).strip()
    require(bool(reason), "RG11", _("Explain the refusal."), "comment")
    sig.status, sig.decided_at, sig.comment = "refused", timezone.now(), reason[:500]
    sig.save(update_fields=["status", "decided_at", "comment"])
    decide(sig.task, actor, {"comment": reason}, decision="rejected")
    return sig


def validate_item(item: InstanceItem) -> None:
    """RG18: pieces are added while the request is open; a new piece of the same name is a new version."""
    require(not item.instance.is_final, "RG18", _("The request is closed."))
    require(item.kind != "link" or item.url, "RG18", _("Give the link."), "url")
    require(item.kind != "file" or item.file, "RG18", _("Attach the file."), "file")
    if item.file and not item.pk:
        max_mb = setting("item_max_mb", item.entity_id)
        require(item.file.size <= max_mb * 1024 * 1024, "RG18", _("File too large (max %(n)s MB).") % {"n": max_mb},
                "file")
        h = hashlib.sha256()
        for chunk in item.file.chunks():
            h.update(chunk)
        item.sha256, item.size = h.hexdigest(), item.file.size
        item.mime_type = getattr(item.file, "content_type", "") or ""
    if not item.pk:
        prev = InstanceItem.objects.filter(instance=item.instance, name=item.name, is_current=True).first()
        if prev:
            prev.is_current = False
            prev.save(update_fields=["is_current"])
            item.previous, item.version = prev, prev.version + 1
        cur = item.instance.current_step
        item.step_key = cur.step.key if cur else ""


def validate_delegation(dlg: Delegation) -> None:
    """RG13: dates in order, not oneself, within P06 days, no chain (the delegate is not absent too)."""
    require(dlg.delegator_id != dlg.delegate_id, "RG13", _("One cannot delegate to oneself."), "delegate_id")
    require(dlg.ends_on >= dlg.starts_on, "RG13", _("The end date follows the start date."), "ends_on")
    max_days = setting("delegation_max_days", dlg.entity_id)
    require((dlg.ends_on - dlg.starts_on).days <= max_days, "RG13",
            _("A delegation lasts at most %(n)s days.") % {"n": max_days}, "ends_on")
    chain = Delegation.objects.filter(entity_id=dlg.entity_id, delegator_id=dlg.delegate_id, is_active=True,
                                      starts_on__lte=dlg.ends_on, ends_on__gte=dlg.starts_on).exclude(pk=dlg.pk)
    require(not chain.exists(), "RG13", _("The delegate is absent during this period too."), "delegate_id")


# ── RG14 External decisions ───────────────────────────────────────────────────────────────────
def issue_link(task: StepTask, actor, data=None) -> dict:
    """F08: a single-use link for an external decider; the token is shown once, only its hash is stored."""
    ensure_perm(actor, f"{M}.manage_definition", entity_id=task.entity_id)
    require(task.status == "pending" and task.external_email, "RG14", _("This step does not wait for an external "
                                                                         "decision."))
    raw = secrets.token_urlsafe(32)
    hours = setting("external_link_hours", task.entity_id)
    ExternalToken.objects.create(entity_id=task.entity_id, task=task, email=task.external_email,
                                 token_hash=hashlib.sha256(raw.encode()).hexdigest(),
                                 expires_at=timezone.now() + dt.timedelta(hours=hours))
    journal(task.instance, "external_link", actor, task.external_email, task)
    return {"token": raw, "expires_in_hours": hours}


@transaction.atomic
def external_decide(raw: str, decision: str, comment: str = "") -> StepTask:
    tok = ExternalToken.objects.select_for_update().filter(
        token_hash=hashlib.sha256(str(raw).encode()).hexdigest()).first()
    require(tok is not None and tok.used_at is None and tok.expires_at > timezone.now(), "RG14",
            _("This link is invalid, already used or expired."))
    task = tok.task
    require(task.status == "pending" and decision in ("approved", "rejected"), "RG14",
            _("This step is no longer waiting for a decision."))
    require(decision == "approved" or comment.strip(), "RG11", _("Explain the rejection."), "comment")
    tok.used_at, tok.decision = timezone.now(), decision
    tok.save(update_fields=["used_at", "decision"])
    journal(task.instance, "external_decision", None, f"{tok.email} : {comment}", task)
    task.comment = comment
    return _close(task, decision, None, f"{tok.email} : {comment}".strip(" :"), None)


# ── Public interface ───────────────────────────────────────────────────────────────────────────
@transaction.atomic
def start(*, entity_id: int, code: str, subject: str, actor, data: dict | None = None,
          source: tuple[str, str, str] | None = None, system: bool = False) -> WorkflowInstance:
    """Start the published circuit `code` (used by triggers and other modules)."""
    from .workflows import instance_flow
    d = WorkflowDefinition.objects.filter(entity_id=entity_id, code=code, status="published").first()
    require(d is not None, "RG03", _("No published circuit with the code %(c)s.") % {"c": code})
    i = WorkflowInstance(entity_id=entity_id, definition=d, subject=subject[:200], data=data or {},
                         requester=actor if getattr(actor, "is_authenticated", False) else None)
    if source:
        i.source_type, i.source_id, i.source_label = (str(x)[:200] for x in source)
    validate_instance(i)
    from omni.vertical import assign_number
    assign_number(i, module=M, setting="numbering.pattern", name="instance")
    i.save()
    if system:
        effect_submit(i, actor, {})
        i.status, i.submitted_at = "in_progress", timezone.now()
        i.save(update_fields=["status", "submitted_at"])
        emit(P + "instance.submitted", payload(i, actor))
        return i
    return instance_flow.run(i, "submit", actor=actor)


# ── SD05 Trigger engine ───────────────────────────────────────────────────────────────────────
_depth = threading.local()


def validate_trigger(t: Trigger) -> None:
    validate_conditions(t.conditions, "conditions")
    validate_conditions(t.unless, "unless")
    require(t.action != "start_workflow" or t.definition_id, "RG16", _("Choose the circuit to start."),
            "definition_id")
    require(not t.event.startswith(P + "trigger"), "RG17", _("A trigger cannot react to the trigger engine."),
            "event")
    if t.pk:
        old = Trigger.objects.get(pk=t.pk)
        if snapshot(old) != snapshot(t):
            t.version = old.version + 1


def snapshot(t: Trigger) -> dict:
    return {"event": t.event, "mode": t.mode, "conditions": t.conditions, "unless": t.unless, "action": t.action,
            "definition_id": t.definition_id, "config": t.config, "is_enabled": t.is_enabled}


def keep_version(t: Trigger) -> None:
    TriggerVersion.objects.get_or_create(entity_id=t.entity_id, trigger=t, version=t.version,
                                         defaults={"snapshot": snapshot(t)})


def _fill(text: str, data: dict) -> str:
    out = str(text or "")
    for k, v in data.items():
        out = out.replace("{" + str(k) + "}", str(v))
    return out


def run_trigger(t: Trigger, event: str, data: dict) -> TriggerRun:
    """RG16: conditions (all / any), then `unless`; RG18: the action and its result are journaled."""
    oid = str(data.get("id", ""))
    if not holds(t.conditions, data, t.mode) or (t.unless and holds(t.unless, data, "any")):
        return TriggerRun.objects.create(entity_id=t.entity_id, trigger=t, event=event, object_id=oid,
                                         status="skipped")
    try:
        with transaction.atomic():
            cfg = t.config or {}
            if t.action == "start_workflow":
                i = start(entity_id=t.entity_id, code=t.definition.code, actor=None, system=True,
                          subject=_fill(cfg.get("subject") or t.name, data), data={**cfg.get("data", {}), **{
                              k: v for k, v in data.items() if isinstance(v, (str, int, float, bool))}},
                          source=(event, oid, _fill(cfg.get("label") or event, data)))
                out = f"{i.number}"
            elif t.action == "create_task":
                from modules.tasks.services.task import create_task
                due = cfg.get("due_days")
                task = create_task(actor=None, entity_id=t.entity_id, title=_fill(cfg.get("title") or t.name,
                                                                                   data)[:200],
                                   assignee_id=cfg.get("assignee_id"), system=True,
                                   due_on=add_working_days(t.entity_id, timezone.localdate(), due) if due else None,
                                   source=(event, oid, event))
                out = f"task {task.pk}"
            else:
                out = _fill(cfg.get("message") or event, data)
        status = "done"
    except Exception as e:                             # noqa: BLE001 — a failing trigger never breaks the event
        status, out = "failed", str(e)[:2000]
    Trigger.objects.filter(pk=t.pk).update(run_count=t.run_count + 1, last_run_at=timezone.now())
    return TriggerRun.objects.create(entity_id=t.entity_id, trigger=t, event=event, object_id=oid, status=status,
                                     output=out)


def on_event(event: str, data: dict) -> None:
    """Bus subscriber: run the enabled triggers of the event's entity, with a depth limit (RG17)."""
    entity_id = data.get("entity_id")
    if not entity_id or event.startswith(P + "trigger"):
        return
    depth = getattr(_depth, "n", 0)
    if depth >= setting("trigger_max_depth", entity_id):
        return
    triggers = list(Trigger.objects.filter(entity_id=entity_id, event=event, is_enabled=True,
                                           archived_at__isnull=True).select_related("definition"))
    if not triggers:
        return
    _depth.n = depth + 1
    try:
        for t in triggers:
            run_trigger(t, event, data)
    finally:
        _depth.n = depth


def test_trigger(t: Trigger, actor, data: dict) -> dict:
    """F12: dry run on a sample payload: says whether it would run, without acting."""
    sample = (data or {}).get("payload") or {}
    would = holds(t.conditions, sample, t.mode) and not (t.unless and holds(t.unless, sample, "any"))
    return {"would_run": would, "action": t.action}


# ── Scheduled task ───────────────────────────────────────────────────────────────────────────
def daily(entity_id: int, today: dt.date | None = None) -> dict:
    """RG15: remind after P02 days of waiting, escalate P03 working days after the due date."""
    today = today or timezone.localdate()
    remind_days, escalate_days = setting("reminder_days", entity_id), setting("escalation_days", entity_id)
    reminded = escalated = 0
    for task in StepTask.objects.filter(entity_id=entity_id, status="pending").select_related("instance", "step"):
        since = task.last_reminded_on or timezone.localtime(task.created_at).date()
        if remind_days and (today - since).days >= remind_days:
            task.reminders_sent += 1
            task.last_reminded_on = today
            task.save(update_fields=["reminders_sent", "last_reminded_on"])
            journal(task.instance, "reminded", None, task.step.name, task)
            emit(P + "step.reminder", payload(task.instance, None, task_id=task.pk, assignee_id=task.assignee_user_id))
            reminded += 1
        if task.due_on and not task.escalated_at and escalate_days is not None and \
                add_working_days(entity_id, task.due_on, escalate_days) <= today:
            task.escalated_at = timezone.now()
            task.save(update_fields=["escalated_at"])
            journal(task.instance, "escalated", None, task.step.name, task)
            emit(P + "step.overdue", payload(task.instance, None, task_id=task.pk, due_on=str(task.due_on)))
            escalated += 1
    return {"reminded": reminded, "escalated": escalated}
