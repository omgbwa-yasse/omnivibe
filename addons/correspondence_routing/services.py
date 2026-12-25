"""Add-on « Routing workflow » (116 → 16): a mail of a given type follows a circuit of module 16.

- A mail type (MailCircuit) names a published circuit: its steps go from office to office (units),
  each with its time allowed (working days).
- `start()` opens the circuit for a mail (at registration or later): a workflow instance about the mail.
- `progress()` says where the mail is: every step, its office, its due date, late or not, who decided.
- Module 16 reminds and escalates late steps every day; this add-on relays those alerts on the mail:
  a note in the mail's thread and a notification to its followers (core collaboration).
"""
from __future__ import annotations

import logging

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.correspondence import permissions as mail_perms
from modules.correspondence.models import Mail
from modules.workflows import services as wf
from modules.workflows.models import StepTask, WorkflowDefinition
from omni import collab
from omni.core.permissions import ensure_perm

from .models import MailCircuit, MailCircuitRun

logger = logging.getLogger("omni.correspondence_routing")
SOURCE = "correspondence.mail"


# ── mail types ─────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def save_circuit(*, actor, entity_id: int, circuit: MailCircuit | None = None, **fields) -> MailCircuit:
    ensure_perm(actor, mail_perms.ADMIN, entity_id=entity_id)
    circuit = circuit or MailCircuit(entity_id=entity_id)
    for f in ("code", "name", "direction", "workflow_id", "close_mail_when_done", "is_active"):
        if f in fields:
            setattr(circuit, f, fields[f])
    if circuit.workflow_id and not WorkflowDefinition.objects.filter(
            pk=circuit.workflow_id, entity_id=entity_id, status="published").exists():
        raise ValidationError({"workflow": [_("Choose a published circuit of this entity.")]})
    circuit.full_clean(exclude=["entity"])
    circuit.save()
    return circuit


def circuits_for(mail: Mail):
    return MailCircuit.objects.filter(entity_id=mail.entity_id, is_active=True,
                                      direction__in=["", mail.direction]).select_related("workflow")


# ── start ──────────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def start(*, mail: Mail, circuit: MailCircuit, actor) -> MailCircuitRun:
    """Open the circuit of the mail's type: its first office receives the mail with its time allowed."""
    ensure_perm(actor, mail_perms.CHANGE, entity_id=mail.entity_id)
    if circuit.entity_id != mail.entity_id or not circuit.is_active:
        raise ValidationError({"circuit_id": [_("Choose an active mail type of this entity.")]})
    if circuit.direction and circuit.direction != mail.direction:
        raise ValidationError({"circuit_id": [_("This mail type is for the other direction.")]})
    if hasattr(mail, "circuit_run"):
        raise ValidationError({"circuit_id": [_("This mail already follows a circuit.")]})
    if mail.status in Mail.FINAL:
        raise ValidationError({"circuit_id": [_("This mail is closed.")]})
    definition = circuit.workflow
    if definition.status != "published":
        raise ValidationError({"circuit_id": [_("The circuit of this mail type is not published.")]})
    i = wf.start(entity_id=mail.entity_id, code=definition.code, actor=actor,
                 subject=f"{mail.number} — {mail.subject}",
                 source=(SOURCE, str(mail.pk), mail.number))
    run = MailCircuitRun.objects.create(entity_id=mail.entity_id, mail=mail, circuit=circuit, instance=i,
                                        started_by=actor)
    collab.follow(mail, actor.pk)
    collab.post_message(mail, actor=actor, kind="note",
                        text=_("Circuit « %(name)s » started.") % {"name": circuit.name})
    first = StepTask.objects.filter(instance=i, status="pending").select_related("step", "assignee_unit").first()
    if first is not None:  # the step's own event fired before the run existed
        on_event("workflows.step.activated", {"id": i.pk, "task_id": first.pk})
    return run


# ── progress ───────────────────────────────────────────────────────────────────────────────────
def progress(mail: Mail) -> dict | None:
    """Every step of the circuit: office, due date, state; the current office and the overall lateness."""
    run = MailCircuitRun.objects.filter(mail=mail).select_related("circuit", "instance__definition").first()
    if run is None:
        return None
    i = run.instance
    today = timezone.localdate()
    tasks = {t.step_id: t for t in StepTask.objects.filter(instance=i).select_related(
        "assignee_unit", "assignee_user", "decided_by").order_by("order", "id")}
    steps = []
    for step in i.definition.steps.select_related("assignee_unit").order_by("order"):
        t = tasks.get(step.pk)
        office = (t.assignee_unit.name if t and t.assignee_unit else
                  step.assignee_unit.name if step.assignee_unit else
                  (t.assignee_user.get_full_name() or t.assignee_user.get_username()) if t and t.assignee_user else "")
        state = t.status if t else "waiting"
        steps.append({
            "key": step.key, "name": step.name, "office": office, "due_days": step.due_days,
            "state": state, "due_on": t.due_on.isoformat() if t and t.due_on else None,
            "late": bool(t and t.status == "pending" and t.due_on and t.due_on < today),
            "days_late": (today - t.due_on).days if t and t.status == "pending" and t.due_on and t.due_on < today
            else 0,
            "decided_by": (t.decided_by.get_full_name() or t.decided_by.get_username()) if t and t.decided_by
            else None,
            "decided_at": t.decided_at.isoformat() if t and t.decided_at else None,
            "comment": t.comment if t else "",
        })
    current = next((s for s in steps if s["state"] == "pending"), None)
    return {"circuit": {"id": run.circuit_id, "name": run.circuit.name}, "instance_id": i.pk,
            "instance_number": i.number, "status": i.status, "due_on": i.due_on.isoformat() if i.due_on else None,
            "late": any(s["late"] for s in steps), "current": current, "steps": steps,
            "started_at": run.started_at.isoformat()}


# ── alerts relayed on the mail (events of module 16) ────────────────────────────────────────────
def _run_of(payload: dict) -> MailCircuitRun | None:
    return MailCircuitRun.objects.filter(instance_id=payload.get("id")).select_related("mail", "circuit").first()


def _task(payload: dict) -> StepTask | None:
    return StepTask.objects.filter(pk=payload.get("task_id")).select_related("step", "assignee_unit").first()


def _office(task: StepTask | None) -> str:
    if task is None:
        return "—"
    return task.assignee_unit.name if task.assignee_unit else task.step.name


def on_event(event: str, payload: dict) -> None:
    run = _run_of(payload)
    if run is None:
        return
    mail, task = run.mail, _task(payload)
    if event == "workflows.step.activated" and task is not None:
        due = f" — {_('due on')} {task.due_on:%d/%m/%Y}" if task.due_on else ""
        _note(mail, _("Step « %(step)s »: the mail is now at %(office)s%(due)s.")
              % {"step": task.step.name, "office": _office(task), "due": due}, notify=False)
    elif event == "workflows.step.reminder" and task is not None:
        _note(mail, _("Reminder: « %(step)s » is still waiting at %(office)s.")
              % {"step": task.step.name, "office": _office(task)}, notify=True)
    elif event == "workflows.step.overdue" and task is not None:
        _note(mail, _("LATE: « %(step)s » at %(office)s was due on %(due)s.")
              % {"step": task.step.name, "office": _office(task), "due": payload.get("due_on", "")}, notify=True)
    elif event in ("workflows.instance.approved", "workflows.instance.rejected"):
        done = event.endswith("approved")
        _note(mail, _("Circuit « %(name)s » ended: %(result)s.")
              % {"name": run.circuit.name, "result": _("approved") if done else _("rejected")}, notify=True)
        if run.circuit.close_mail_when_done and mail.status not in Mail.FINAL:
            Mail.objects.filter(pk=mail.pk).update(status=Mail.Status.CLOSED, closed_at=timezone.now())


def _note(mail: Mail, text: str, *, notify: bool) -> None:
    """A system message in the mail's thread; `notify`: as a message to its followers."""
    from omni.core.models import RecordMessage
    RecordMessage.objects.create(entity_id=mail.entity_id, res_model=collab.res_model(mail), res_id=str(mail.pk),
                                 author=None, body=text[:8000], kind="comment" if notify else "note")
    if notify:
        collab._notify(mail, actor=None, recipients=collab.followers(mail),
                       title=f"{mail.number} — {text}"[:200], link=f"/mail/{mail.pk}")


def safe_on_event(event: str, payload: dict) -> None:
    """An add-on failure never breaks the circuit or the mail: logged and skipped."""
    try:
        on_event(event, payload)
    except Exception:  # noqa: BLE001
        logger.exception("correspondence_routing: %s not relayed", event)


EVENTS = ("workflows.step.activated", "workflows.step.reminder", "workflows.step.overdue",
          "workflows.instance.approved", "workflows.instance.rejected")
