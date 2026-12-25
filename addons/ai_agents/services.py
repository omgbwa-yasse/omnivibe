"""Scheduled AI agents: each run is a fresh assistant conversation in the owner's name (module 8 services)."""

from __future__ import annotations

import datetime as dt
import logging

from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone

from modules.ai_assistant import permissions as ai_perms
from modules.ai_assistant import services as ai
from modules.ai_assistant.models import ToolCall
from modules.notifications.models import Notification
from omni.core.permissions import has_perm
from omni.core.settings import get_setting

from .models import Agent, Run

log = logging.getLogger(__name__)
NAME = "ai_agents"


def next_run(agent: Agent, after: dt.datetime | None = None) -> dt.datetime | None:
    """The first slot strictly after `after` (local time of the server); none for an on-demand agent."""
    if agent.frequency == Agent.Frequency.MANUAL:
        return None
    now = timezone.localtime(after or timezone.now())
    if agent.frequency == Agent.Frequency.HOURLY:
        return (now + dt.timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
    at = now.replace(hour=agent.hour, minute=0, second=0, microsecond=0)
    if agent.frequency == Agent.Frequency.DAILY:
        return at if at > now else at + dt.timedelta(days=1)
    if agent.frequency == Agent.Frequency.WEEKLY:
        at += dt.timedelta(days=(agent.weekday - at.weekday()) % 7)
        return at if at > now else at + dt.timedelta(days=7)
    first = at.replace(day=1)  # monthly: the 1st of the month
    if first > now:
        return first
    y, m = (first.year + first.month // 12, first.month % 12 + 1)
    return first.replace(year=y, month=m, day=1)


def _check(user, entity_id: int) -> None:
    if not has_perm(user, ai_perms.USE, entity_id=entity_id):
        raise PermissionDenied(ai_perms.USE)


def save_agent(*, user, entity_id: int, agent: Agent | None = None, **fields) -> Agent:
    _check(user, entity_id)
    name = str(fields.get("name", agent.name if agent else "")).strip()
    text = str(fields.get("instructions", agent.instructions if agent else "")).strip()
    errors = {}
    if not name:
        errors["name"] = ["Donnez un nom à l'agent."]
    if not text:
        errors["instructions"] = ["Écrivez la consigne de l'agent."]
    freq = fields.get("frequency", agent.frequency if agent else Agent.Frequency.DAILY)
    if freq not in Agent.Frequency.values:
        errors["frequency"] = ["Fréquence inconnue."]
    try:
        hour = int(fields.get("hour", agent.hour if agent else 8))
        weekday = int(fields.get("weekday", agent.weekday if agent else 0))
        assert 0 <= hour <= 23 and 0 <= weekday <= 6
    except (TypeError, ValueError, AssertionError):
        errors["hour"] = ["Heure entre 0 et 23, jour entre 0 (lundi) et 6."]
        hour, weekday = 8, 0
    if agent is None:
        cap = int(get_setting(NAME, "max_agents", entity=entity_id) or 10)
        if Agent.objects.filter(owner=user, entity_id=entity_id).count() >= cap:
            errors["name"] = [f"Vous avez déjà {cap} agents : supprimez-en un d'abord."]
    if errors:
        raise ValidationError(errors)
    from .mentions import make_handle

    handle = make_handle(user=user, entity_id=entity_id, wanted=str(fields.get("handle") or "") or name, agent=agent)
    agent = agent or Agent(entity_id=entity_id, owner=user)
    agent.handle = handle
    agent.name, agent.instructions, agent.frequency, agent.hour, agent.weekday = name[:80], text, freq, hour, weekday
    if "is_active" in fields:
        agent.is_active = bool(fields["is_active"])
    agent.next_run_at = next_run(agent) if agent.is_active else None
    agent.save()
    return agent


def run_agent(agent: Agent) -> Run:
    """Run once now: new conversation in the owner's name, answer kept, owner notified."""
    try:
        conv = ai.start_conversation(user=agent.owner, entity_id=agent.entity_id)
        conv.title = f"Agent · {agent.name}"[:80]
        conv.save(update_fields=["title"])
        answer = ai.send_message(
            user=agent.owner, conversation=conv, text=f"[Agent programmé « {agent.name} »]\n{agent.instructions}"
        )
        waiting = conv.tool_calls.filter(status=ToolCall.Status.PENDING).exists()
        run = Run.objects.create(
            agent=agent,
            status=Run.Status.WAITING if waiting else Run.Status.DONE,
            answer=(answer.content or "")[:20000],
            conversation_id=conv.pk,
        )
    except Exception as exc:  # a failing agent must not stop the others
        log.exception("ai agent %s", agent.pk)
        run = Run.objects.create(agent=agent, status=Run.Status.FAILED, answer=str(exc)[:2000])
    now = timezone.now()
    Agent.objects.filter(pk=agent.pk).update(
        last_run_at=now, next_run_at=next_run(agent, now) if agent.is_active else None
    )
    label = {"done": "a terminé", "waiting": "attend votre confirmation", "failed": "a échoué"}[run.status]
    Notification.objects.create(
        entity_id=agent.entity_id,
        recipient=agent.owner,
        kind="ai_agent_run",
        event="ai_agents.run",
        title=f"Agent « {agent.name} » {label}",
        params={"agent": agent.name, "status": run.status},
        link=f"/assistant?c={run.conversation_id}" if run.conversation_id else "/assistant/agents",
        object_type="ai_agent",
        object_id=str(agent.pk),
    )
    return run


def run_due(now: dt.datetime | None = None) -> int:
    from omni.core.activation import is_enabled

    due = Agent.objects.filter(is_active=True, next_run_at__lte=now or timezone.now()).select_related("owner")
    n = 0
    for agent in due:
        if is_enabled(NAME, agent.entity_id):
            run_agent(agent)
            n += 1
    return n
