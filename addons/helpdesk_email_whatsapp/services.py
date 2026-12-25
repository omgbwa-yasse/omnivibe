"""Add-on helpdesk_email_whatsapp — RG01 a customer message on a channel of P01 opens a ticket (requester: a technical
account; title from the subject or the first words), RG02 the next customer messages become public comments of the
same ticket (and resume a waiting ticket), RG03 a public comment of an agent is sent back to the customer by the
conversation's channel, RG04 the resolution is announced (P03). No loop: what the technical account writes is never
sent back."""
from __future__ import annotations

import logging

from django.contrib.auth import get_user_model
from django.db import transaction

from modules.communication import services as comm
from modules.communication.models import Conversation, Message
from modules.helpdesk.models import TicketCategory, TicketComment
from modules.helpdesk.services import tickets as hd
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import TicketLink

NAME = "helpdesk_email_whatsapp"
ROBOT = "robot-helpdesk-inbox"
logger = logging.getLogger("omni.helpdesk_email_whatsapp")


def robot(entity_id: int):
    from omni.core.models import Grant

    user, created = get_user_model().objects.get_or_create(username=ROBOT, defaults={
        "first_name": "Boîte de réception", "last_name": "(client)"})
    if created:
        user.set_unusable_password()
        user.save()
    Grant.objects.get_or_create(user=user, entity_id=entity_id, permission="helpdesk.submit")
    return user


def channels(entity_id: int) -> set[str]:
    return {c.strip() for c in str(get_setting(NAME, "channels", entity=entity_id) or "").split(",") if c.strip()}


def _title(conv: Conversation, body: str) -> str:
    if conv.subject:
        return conv.subject[:200]
    words = " ".join(body.split())
    return (words[:80] + "…") if len(words) > 80 else words or f"Message {conv.number}"


def _from(conv: Conversation) -> str:
    who = conv.customer_name or conv.customer_address
    return f"{who} ({conv.channel.get_kind_display()} {conv.customer_address})" if who != conv.customer_address \
        else f"{who} ({conv.channel.get_kind_display()})"


@transaction.atomic
def file_message(msg: Message) -> TicketLink | None:
    """RG01 / RG02 — idempotent on the message id."""
    conv = msg.conversation
    eid = conv.entity_id
    if conv.channel.kind not in channels(eid):
        return None
    link = TicketLink.objects.select_for_update().filter(conversation=conv).select_related("ticket").first()
    if link and msg.pk <= link.last_message_id:
        return link
    body = msg.body + (f"\n{msg.attachment_url}" if msg.attachment_url else "")
    bot = robot(eid)
    if link is None or link.ticket.status in ("closed", "cancelled"):
        code = str(get_setting(NAME, "category_code", entity=eid) or "")
        cat = TicketCategory.objects.filter(entity_id=eid, code=code, is_active=True).first() if code else None
        t = hd.create_ticket(actor=bot, entity_id=eid, title=_title(conv, msg.body),
                             description=f"De : {_from(conv)}\n\n{body}", category_id=cat.pk if cat else None)
        if link is None:
            link = TicketLink.objects.create(entity_id=eid, conversation=conv, ticket=t, last_message_id=msg.pk)
        else:
            link.ticket, link.last_message_id = t, msg.pk
            link.save(update_fields=["ticket", "last_message_id"])
        return link
    hd.add_comment(actor=bot, ticket=link.ticket, body=body)
    link.last_message_id = msg.pk
    link.save(update_fields=["last_message_id"])
    return link


def on_message_received(event: str, payload: dict) -> None:
    eid = payload.get("entity_id")
    if not is_enabled(NAME, eid):
        return
    msg = Message.objects.filter(pk=payload.get("message_id"), entity_id=eid, direction="in").select_related(
        "conversation__channel").first()
    if msg is not None:
        file_message(msg)


def _answer(link: TicketLink, actor, text: str) -> None:
    try:
        comm.reply(link.conversation, actor, {"text": text})
    except Exception as e:  # noqa: BLE001 — the ticket stays right; the agent sees the failure in the inbox
        logger.warning("helpdesk answer of ticket %s not sent: %s", link.ticket_id, e)


def on_comment_added(event: str, payload: dict) -> None:
    """RG03 — the newest public comment of an agent goes to the customer, once."""
    link = TicketLink.objects.filter(ticket_id=payload.get("ticket_id")).select_related("conversation").first()
    if link is None or not is_enabled(NAME, link.entity_id):
        return
    with transaction.atomic():
        link = TicketLink.objects.select_for_update().get(pk=link.pk)
        c = TicketComment.objects.filter(ticket_id=link.ticket_id, internal=False).exclude(
            author__username=ROBOT).order_by("-created_at").first()
        if c is None or str(c.pk) == link.last_comment_id:
            return
        link.last_comment_id = str(c.pk)
        link.save(update_fields=["last_comment_id"])
    _answer(link, c.author, c.body)


def on_ticket_resolved(event: str, payload: dict) -> None:
    link = TicketLink.objects.filter(ticket_id=payload.get("ticket_id")).select_related("conversation",
                                                                                       "ticket").first()
    if link is None or not is_enabled(NAME, link.entity_id) or not get_setting(NAME, "notify_resolved",
                                                                              entity=link.entity_id):
        return
    t = link.ticket
    actor = get_user_model().objects.filter(pk=payload.get("actor_id")).first() or t.assignee or robot(t.entity_id)
    _answer(link, actor, f"Votre demande {t.number} est résolue : {t.resolution}")
