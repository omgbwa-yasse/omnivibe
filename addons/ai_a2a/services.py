"""Delegation between agents: the assistant, or an agent at work, hands a task to another agent and gets its answer.

Nothing changes in the modules nor in the agents: the add-on gives the model one tool (omni/ai_tools.py),
`delegate`, and runs the chosen agent as the scheduled runs do — a fresh conversation in its owner's name, so
the agent acts with its owner's rights only.

RG01 — an agent takes tasks from its owner only, unless its owner opened it to the entity (Openness).
RG02 — a delegation never goes deeper than P01 levels (an agent delegating to another…), nor back to an agent
already in the chain: no loop.
RG03 — the task is capped (P02 characters); every delegation is journalled with its answer.
RG04 — an action that needs a confirmation stays pending in the delegated conversation (status « waiting »):
it is never confirmed on behalf of anyone.
"""
from __future__ import annotations

import contextvars
import logging

from addons.ai_agents.models import Agent
from modules.ai_assistant import services as ai
from modules.ai_assistant.models import ToolCall
from omni.core.settings import get_setting

from .models import Delegation, Openness

log = logging.getLogger(__name__)
_chain: contextvars.ContextVar[tuple[int, ...]] = contextvars.ContextVar("ai_a2a_chain", default=())


def reachable(user, entity_id: int):
    """Agents this user may hand a task to."""
    open_ids = Openness.objects.filter(scope=Openness.Scope.ENTITY).values("agent_id")
    from django.db.models import Q
    return Agent.objects.filter(Q(owner=user) | Q(pk__in=open_ids), entity_id=entity_id, is_active=True)


def delegate(*, user, entity_id: int, agent: str = "", task: str = "") -> dict:
    handle = agent.strip().lstrip("@").lower()
    chain = _chain.get()
    depth = len(chain) + 1
    target = reachable(user, entity_id).filter(handle=handle).first()
    cap = int(get_setting("ai_a2a", "max_task_chars", entity=entity_id) or 4000)
    log_row = Delegation(entity_id=entity_id, requested_by=user, handle=handle, task=task[:cap], depth=depth,
                         to_agent=target, from_agent_id=chain[-1] if chain else None)
    max_depth = int(get_setting("ai_a2a", "max_depth", entity=entity_id) or 2)
    if target is None or not task.strip():
        log_row.status, log_row.answer = Delegation.Status.REFUSED, "Agent inconnu ou fermé, ou tâche vide."
    elif depth > max_depth or target.pk in chain:
        log_row.status, log_row.answer = Delegation.Status.REFUSED, "Chaîne de délégation trop longue ou en boucle."
    if log_row.status:
        log_row.save()
        agents = ", ".join(f"@{a.handle}" for a in reachable(user, entity_id).exclude(handle="")[:20]) or "aucun"
        return {"output": f"Refused: {log_row.answer} Agents you may delegate to: {agents}."}
    token = _chain.set((*chain, target.pk))
    try:
        conv = ai.start_conversation(user=target.owner, entity_id=entity_id)
        conv.title = f"Délégation · {target.name}"[:80]
        conv.save(update_fields=["title"])
        who = user.get_full_name() or user.get_username()
        answer = ai.send_message(user=target.owner, conversation=conv,
                                 text=f"[Tâche déléguée par {who} à l'agent « {target.name} »]\n"
                                      f"{target.instructions}\n\nTâche : {log_row.task}")
        waiting = conv.tool_calls.filter(status=ToolCall.Status.PENDING).exists()
        log_row.status = Delegation.Status.WAITING if waiting else Delegation.Status.DONE
        log_row.answer, log_row.conversation_id = (answer.content or "")[:20000], conv.pk
    except Exception as exc:  # noqa: BLE001 — a failing agent answers with its error, the caller goes on
        log.exception("ai_a2a delegation to %s", target.pk)
        log_row.status, log_row.answer = Delegation.Status.FAILED, str(exc)[:2000]
    finally:
        _chain.reset(token)
    log_row.save()
    note = " (an action waits for its owner's confirmation)" if log_row.status == "waiting" else ""
    return {"output": f"Answer of @{target.handle}{note}:\n{log_row.answer}", "delegation": log_row.pk}


def register() -> None:
    from omni.ai_tools import Tool, register as add
    add(Tool(
        name="delegate", module="ai_a2a", access="read", handler=delegate,
        description=("Hand a task to another AI agent by its handle (e.g. `veille-courrier`) and get its answer. "
                     "Use it when a task belongs to an agent the user set up for it."),
        parameters={"type": "object", "properties": {"agent": {"type": "string"}, "task": {"type": "string"}},
                    "required": ["agent", "task"]}))


def _json(request):
    import json
    try:
        return json.loads(request.body or "{}")
    except ValueError:
        return {}


def delegations_view(request):
    """GET ai_a2a/delegations?entity=… → the delegations asked by the user or given to their agents."""
    from django.db.models import Q
    from django.http import JsonResponse

    from omni.api import _auth
    if denied := _auth(request):
        return denied
    raw = request.GET.get("entity", "")
    qs = Delegation.objects.filter(Q(requested_by=request.user) | Q(to_agent__owner=request.user))
    if raw.isdigit():
        qs = qs.filter(entity_id=int(raw))
    data = [{"id": d.pk, "agent": d.handle, "task": d.task[:300], "status": d.status, "answer": d.answer[:1000],
             "depth": d.depth, "conversation": d.conversation_id, "at": d.created_at.isoformat()} for d in qs[:100]]
    return JsonResponse({"data": data})


def openness_view(request, agent_id: int):
    """POST ai_a2a/agents/<id>/openness {"scope": "owner"|"entity"} — by the owner of the agent only."""
    from django.http import JsonResponse

    from omni.api import _auth
    if denied := _auth(request):
        return denied
    agent = Agent.objects.filter(pk=agent_id, owner=request.user).first()
    if agent is None:
        return JsonResponse({"message": "Not found"}, status=404)
    if request.method == "POST":
        scope = str(_json(request).get("scope", ""))
        if scope not in Openness.Scope.values:
            return JsonResponse({"errors": {"scope": ["owner ou entity"]}}, status=422)
        Openness.objects.update_or_create(agent=agent, defaults={"scope": scope})
    row = Openness.objects.filter(agent=agent).first()
    return JsonResponse({"agent": agent.pk, "scope": row.scope if row else Openness.Scope.OWNER})
