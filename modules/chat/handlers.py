"""Reactions of module 15: creator of a channel, counters and notifications of a message, unit channels."""

from django.db.models.signals import post_save

from omni.events import bus

from . import services as s
from .models import Channel, Message


def _channel(sender, instance, created, **kw):
    if created and not kw.get("raw"):
        s.on_channel_created(instance)


def _message(sender, instance, created, **kw):
    if not kw.get("raw"):
        s.on_message_saved(instance, created)


def _assignment(sender, instance, **kw):
    """RG07: a change of assignment updates the unit channels of the entity."""
    if kw.get("raw"):
        return
    from omni.core.activation import is_enabled
    entity_id = instance.position.unit.entity_id
    if is_enabled("chat", entity_id):
        s.sync_unit_channels(entity_id)


def _notify(event: str, payload: dict) -> None:
    """Mentions and messages of a discussion go through module 5 Notifications when it is enabled."""
    if not payload.get("recipient_ids"):
        return
    try:
        from modules.notifications.rules import Rule
        from modules.notifications.services import deliver
    except ImportError:
        return
    from django.utils.translation import gettext as _
    rule = Rule("chat_message", event, lambda p: p["recipient_ids"],
                lambda p: (_("New message in #%(c)s") % {"c": p["channel_name"]}) if p.get("channel_name")
                else _("New message"), lambda p: f"/chat?channel={p['channel_id']}", "chat.message", "id")
    deliver(rule=rule, payload=payload)


post_save.connect(_channel, sender=Channel, weak=False, dispatch_uid="chat.channel_created")
post_save.connect(_message, sender=Message, weak=False, dispatch_uid="chat.message_saved")
post_save.connect(_assignment, sender="omni_core.Assignment", weak=False, dispatch_uid="chat.assignment")
bus.subscribe("chat.message.posted", _notify)
