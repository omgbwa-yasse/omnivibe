"""Tagging an agent by its handle: « @veille-courrier fais le point de cette semaine ».

- In the assistant: the AI follows the tagged agent's instructions for that request.
- In a chat channel, a workplace or the notes of a record (through module 140's tagging of the AI): the agent
  acts in the thread with the rights of the person who tagged it, exactly like « @IA ».
Agents are personal: a handle only works for the agent's owner. Handles never collide with an app name."""

from __future__ import annotations

import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.text import slugify

from omni.core.activation import is_enabled

from .models import Agent

NAME = "ai_agents"
HANDLE = re.compile(r"(?<![\w@/])@([a-z0-9][a-z0-9-]{1,39})\b", re.I)
RESERVED = {"ia", "ai", "all", "here", "tous"}


def make_handle(*, user, entity_id: int, wanted: str, agent: Agent | None) -> str:
    base = slugify(wanted)[:40].strip("-") or "agent"
    if base.replace("-", "_") in settings.OMNI_MODULES or base in RESERVED:
        base = f"agent-{base}"[:40]
    taken = set(Agent.objects.filter(owner=user, entity_id=entity_id).exclude(pk=getattr(agent, "pk", None))
                .values_list("handle", flat=True))
    if agent and agent.handle == base:
        return base
    handle, n = base, 2
    while handle in taken:
        handle, n = f"{base[:36]}-{n}", n + 1
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,39}", handle):
        raise ValidationError({"handle": ["Identifiant invalide (lettres, chiffres, tirets)."]})
    return handle


def tagged(user_id: int | None, entity_id: int, text: str) -> list[Agent]:
    if not user_id or not text or not is_enabled(NAME, entity_id):
        return []
    handles = {h.lower() for h in HANDLE.findall(text)}
    if not handles:
        return []
    return list(Agent.objects.filter(owner_id=user_id, entity_id=entity_id, handle__in=handles))


def system_line(user, entity_id: int, text: str) -> str:
    """For the assistant: the instructions of the agents tagged in the user's latest message."""
    parts = [f"The user tagged the agent « {a.name} » (@{a.handle}). For this request, act as this agent and "
             f"follow its standing instructions:\n{a.instructions}" for a in tagged(getattr(user, "pk", None),
                                                                                  entity_id, text)]
    return "\n\n".join(parts)


def suggestions(user, entity_id: int) -> list[dict]:
    if not is_enabled(NAME, entity_id):
        return []
    return [{"handle": a.handle, "name": a.name}
            for a in Agent.objects.filter(owner=user, entity_id=entity_id).exclude(handle="")]


def tags(author_id: int | None, entity_id: int, text: str) -> bool:
    """For module 140: does this message tag one of its author's agents?"""
    return bool(tagged(author_id, entity_id, text))
