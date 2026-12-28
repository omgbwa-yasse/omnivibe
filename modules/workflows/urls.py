"""API and generic screens of module 16 (/apps/workflows), plus my tasks and the public external decision."""

import functools
import json

from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import ensure_perm
from omni.vertical import REGISTRY, VResource, _error

from . import (
    dashboard,  # noqa: F401  (indicators)
    i18n,  # noqa: F401  (French labels)
)
from . import services as s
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
    WorkflowCategory,
    WorkflowDefinition,
    WorkflowInstance,
    WorkflowStep,
    WorkflowTransition,
)
from .workflows import definition_flow, instance_flow

M = "workflows"
BASE = ["id", "entity_id"]
REF = ["code", "name", "order", "is_active"]
R = []


def guard(perm: str, fn):
    @functools.wraps(fn)
    def run(obj, actor, data):
        ensure_perm(actor, f"{M}.{perm}", entity_id=obj.entity_id)
        return fn(obj, actor, data)

    return run


def res(model, slug, label, group, fields, writable=(), **kw):
    kw.setdefault("filters", set())
    R.append(VResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group,
                       fields=[*BASE, *fields], writable=list(writable), **kw))


CIRC, REQ, DELEG, AUTO, REFS = "Circuits", "Demandes", "Délégations", "Automatisations", "Référentiels"

# SD02 Circuits
DEF_W = ["code", "name", "description", "category_id", "form_schema", "bpmn_xml", "visibility", "sla_days"]
res(WorkflowDefinition, "definitions", "Circuits", CIRC,
    [*DEF_W, "version", "previous_id", "status", "status_reason", "published_at", "retired_at"], DEF_W,
    workflow=definition_flow, validate=s.validate_definition, ordering="code",
    filters={"status", "code", "category_id"}, actions={"new_version": s.new_version})
STEP_W = ["definition_id", "key", "name", "order", "kind", "assignment", "assignee_user_id", "assignee_unit_id",
          "assignee_position_id", "external_email", "due_days", "instructions", "checklist", "allow_delegation"]
res(WorkflowStep, "steps", "Étapes", CIRC, STEP_W, STEP_W, validate=s.validate_step, ordering="order",
    filters={"definition_id", "kind"})
TR_W = ["definition_id", "source_id", "target_id", "outcome", "name", "condition", "is_default", "order"]
res(WorkflowTransition, "transitions", "Transitions", CIRC, TR_W, TR_W, validate=s.validate_transition,
    filters={"definition_id", "source_id"})

# SD03 Requests
INST_W = ["definition_id", "subject", "data", "priority", "requester_unit_id", "source_type", "source_id",
          "source_label"]
res(WorkflowInstance, "instances", "Demandes", REQ,
    ["number", *INST_W, "requester_id", "current_step_id", "due_on", "status", "status_reason", "submitted_at",
     "decided_at"], INST_W, workflow=instance_flow, validate=s.validate_instance,
    numbering={"setting": "numbering.pattern", "name": "instance"},
    filters={"status", "definition_id", "requester_id", "priority"}, action_perms=("view_all",))
res(StepTask, "tasks", "Étapes à décider", REQ,
    ["instance_id", "step_id", "order", "assignee_user_id", "assignee_unit_id", "acting_for_id", "external_email",
     "due_on", "status", "decided_by_id", "decided_at", "comment", "reminders_sent", "escalated_at"],
    ["comment"], ordering="due_on", filters={"status", "instance_id", "assignee_user_id", "assignee_unit_id"},
    actions={"approve": s.approve, "reject": s.reject, "reassign": s.reassign, "issue_link": s.issue_link},
    action_perms=("approve", "manage_definition"))
res(ChecklistItem, "checklist", "Listes de contrôle", REQ,
    ["task_id", "label", "is_required", "is_done", "done_by_id", "done_at"], ["task_id", "label", "is_required"],
    filters={"task_id", "is_done"}, actions={"tick": s.tick})
res(Signature, "signatures", "Signatures", REQ, ["task_id", "signer_id", "status", "digest", "comment",
                                                    "decided_at"], ["comment"],
    filters={"task_id", "signer_id", "status"}, actions={"sign": s.sign, "refuse": s.refuse_signature})
res(InstanceItem, "items", "Pièces", REQ,
    ["instance_id", "kind", "name", "file", "url", "note", "mime_type", "size", "sha256", "version", "previous_id",
     "is_current", "step_key"], ["instance_id", "kind", "name", "file", "url", "note"], validate=s.validate_item,
    filters={"instance_id", "is_current", "kind"})
res(Watcher, "watchers", "Observateurs", REQ, ["instance_id", "user_id"], ["instance_id", "user_id"],
    filters={"instance_id", "user_id"})
res(InstanceEvent, "journal", "Journal des demandes", REQ, ["instance_id", "task_id", "user_id", "action", "message",
                                                              "at"], [], ordering="-at",
    filters={"instance_id", "action"})

# SD04 Delegations
DLG_W = ["delegator_id", "delegate_id", "starts_on", "ends_on", "definition_id", "reason", "is_active"]
res(Delegation, "delegations", "Délégations et intérims", DELEG, DLG_W, DLG_W, validate=s.validate_delegation,
    ordering="-starts_on", filters={"delegator_id", "delegate_id", "is_active"})
res(ExternalToken, "external-links", "Liens de décision externe", DELEG,
    ["task_id", "email", "expires_at", "used_at", "decision"], [], filters={"task_id"})

# SD05 Automations
TRG_W = ["name", "description", "event", "mode", "conditions", "unless", "action", "definition_id", "config",
         "is_enabled", "order"]
res(Trigger, "triggers", "Déclencheurs", AUTO, [*TRG_W, "version", "run_count", "last_run_at"], TRG_W,
    validate=s.validate_trigger, ordering="order", filters={"event", "is_enabled", "action"},
    actions={"test": guard("change_trigger", s.test_trigger)})
res(TriggerVersion, "trigger-versions", "Versions des déclencheurs", AUTO, ["trigger_id", "version", "snapshot"], [],
    filters={"trigger_id"})
res(TriggerRun, "trigger-runs", "Exécutions des déclencheurs", AUTO,
    ["trigger_id", "event", "object_id", "status", "output", "at"], [], ordering="-at",
    filters={"trigger_id", "status", "event"})

# SD01 Referentials
res(WorkflowCategory, "categories", "Catégories de circuits", REFS, REF, REF, ordering="order")
res(WorkCalendar, "calendars", "Calendriers ouvrés", REFS, ["name", "weekend_days", "is_default"],
    ["name", "weekend_days", "is_default"])
res(Holiday, "holidays", "Jours fériés", REFS, ["calendar_id", "date", "label"], ["calendar_id", "date", "label"],
    ordering="date", filters={"calendar_id", "date"})


def my_tasks_view(request):
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    rows = [{"id": t.pk, "instance_id": t.instance_id, "number": t.instance.number, "subject": t.instance.subject,
             "step": t.step.name, "kind": t.step.kind, "due_on": t.due_on, "acting_for_id": t.acting_for_id}
            for t in s.my_tasks(request.user).filter(instance__status="in_progress")[:200]]
    return JsonResponse({"data": rows, "total": len(rows)}, json_dumps_params={"default": str})


@csrf_exempt
def external_view(request, token: str):
    """Public page of an external decider: GET = what to decide, POST {decision, comment} = decide (RG14)."""
    import hashlib

    from django.utils import timezone
    tok = ExternalToken.objects.filter(token_hash=hashlib.sha256(token.encode()).hexdigest()).select_related(
        "task__instance", "task__step").first()
    if tok is None or tok.used_at or tok.expires_at <= timezone.now():
        return JsonResponse({"message": "Ce lien n'est plus valable."}, status=404)
    if request.method == "POST":
        try:
            body = json.loads(request.body or b"{}")
            s.external_decide(token, str(body.get("decision", "")), str(body.get("comment", "")))
        except Exception as e:                       # noqa: BLE001
            return _error(e)
        return JsonResponse({"ok": True})
    t = tok.task
    return JsonResponse({"subject": t.instance.subject, "number": t.instance.number, "step": t.step.name,
                         "instructions": t.step.instructions, "expires_at": tok.expires_at.isoformat()})


urlpatterns = [path(f"{M}/my-tasks", my_tasks_view), path(f"{M}/decision/<str:token>", external_view)] + [
    u for r in R for u in r.urls()]
assert [r.endpoint for r in REGISTRY[M]] == [r.endpoint for r in R]

# Work lists kept in the menu although they belong to a parent record.
from omni.vertical import show_in_menu  # noqa: E402

show_in_menu(M, "tasks", "signatures")

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("workflows", "instances", "tasks", "definitions", create="instances")
