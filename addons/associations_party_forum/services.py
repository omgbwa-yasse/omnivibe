from django.core.exceptions import ValidationError
from django.utils.text import slugify
from django.utils.translation import gettext as _
import uuid

from modules.chat.models import Channel, ChannelMember
from modules.chat.services import post as post_chat_message

from .models import PartyForumTopic


def create_topic(*, actor, entity_id: int, party, representation=None, title: str, body: str = "") -> PartyForumTopic:
    if not party.type.is_party:
        raise ValidationError({"party": [_("Cette association n'est pas un parti politique.") ]})
    if representation and representation.association_id != party.id:
        raise ValidationError({"representation": [_("Cette représentation appartient à un autre parti.") ]})
    title = title.strip()[:200]
    if not title:
        raise ValidationError({"title": [_("Donnez un titre au sujet.") ]})
    base = slugify(title)[:70] or "forum"
    name = f"{base}-{party.pk}-{uuid.uuid4().hex[:8]}"
    channel = Channel.objects.create(
        entity_id=entity_id,
        kind="public",
        name=name,
        topic=title,
        description=str(body or "")[:250],
        created_by=actor,
        updated_by=actor,
    )
    ChannelMember.objects.update_or_create(
        channel=channel,
        user=actor,
        defaults={
            "entity_id": entity_id,
            "role": "admin",
            "created_by": actor,
            "updated_by": actor,
        },
    )
    topic = PartyForumTopic.objects.create(
        entity_id=entity_id,
        association=party,
        representation=representation,
        channel=channel,
        title=title,
        description=body,
        created_by=actor,
        updated_by=actor,
    )
    if body:
        post_chat_message(user=actor, channel=channel, body=body)
    return topic


def post_topic(*, actor, topic: PartyForumTopic, body: str, parent_id: int | None = None):
    if topic.status != "open":
        raise ValidationError({"topic": [_("Ce sujet est fermé.") ]})
    if not ChannelMember.objects.filter(channel=topic.channel, user=actor, archived_at__isnull=True).exists():
        ChannelMember.objects.create(
            entity_id=topic.entity_id,
            channel=topic.channel,
            user=actor,
            role="member",
            created_by=actor,
            updated_by=actor,
        )
    return post_chat_message(user=actor, channel=topic.channel, body=body, parent_id=parent_id)
