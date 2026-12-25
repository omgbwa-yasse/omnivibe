"""Add-on chat_workplaces — the workspace conversations of a person, read and answered from the chat.

Everything goes through module 137's own rules (membership, RG12 can_post, mentions, events): the add-on
only lists and relays. A channel is open to every member of its space; group and private discussions to
their participants.
"""
from __future__ import annotations

from django.db.models import Max, Q
from django.utils import timezone

from modules.workplaces import services as wp
from modules.workplaces.models import Conversation, Message, Participant
from omni.core.permissions import PermissionDenied, accessible_entities

LIMIT = 50


def conversations(user, entity_id: int | None = None):
    """Conversations the person may read, the latest activity first."""
    entities = list(accessible_entities(user).values_list("pk", flat=True))
    if entity_id is not None:
        entities = [e for e in entities if e == entity_id]
    spaces = wp.member_workplaces(user, entities)
    qs = Conversation.objects.filter(workplace__in=spaces, workplace__status="active", archived_at__isnull=True)
    qs = qs.filter(Q(kind="channel") | Q(participants__user=user)).distinct()
    return qs.select_related("workplace").annotate(last=Max("messages__created_at")).order_by("-last", "-pk")


def readable(user, pk: int) -> Conversation:
    c = conversations(user).filter(pk=pk).first()
    if c is None:
        raise PermissionDenied("workplaces.view_conversation")
    return c


def unread(user, c: Conversation) -> int:
    p = Participant.objects.filter(conversation=c, user=user).first()
    since = p.last_read_at if p else None
    qs = Message.objects.filter(conversation=c).exclude(author=user)
    return qs.filter(created_at__gt=since).count() if since else (qs.count() if p else 0)


def messages(user, c: Conversation) -> list[Message]:
    rows = list(Message.objects.filter(conversation=c).select_related("author").order_by("-created_at")[:LIMIT])
    Participant.objects.filter(conversation=c, user=user).update(last_read_at=timezone.now())
    return rows[::-1]


def post(user, c: Conversation, body: str) -> Message:
    """Write in the conversation exactly as the space would (module 137 rules RG12, mentions, event)."""
    msg = Message(entity_id=c.entity_id, conversation=c, body=body, created_by=user, updated_by=user)
    wp.message_rules(msg, True)
    msg.save()
    return msg
