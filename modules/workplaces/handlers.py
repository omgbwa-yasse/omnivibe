"""Post-save reactions of module 137: owner and template folders of a new space, quota, feed, participants."""

from django.db.models.signals import post_save

from . import services as s
from .models import Conversation, Document, Message, Workplace


def _wp(sender, instance, created, **kw):
    if created and not kw.get("raw"):
        s.on_created(instance)


def _doc(sender, instance, created, **kw):
    if not kw.get("raw"):
        s.on_document_saved(instance, created)


def _conv(sender, instance, created, **kw):
    if not kw.get("raw"):
        s.on_conversation_saved(instance, created)


def _msg(sender, instance, created, **kw):
    if not kw.get("raw"):
        s.on_message_saved(instance, created)


post_save.connect(_wp, sender=Workplace, weak=False, dispatch_uid="workplaces.created")
post_save.connect(_doc, sender=Document, weak=False, dispatch_uid="workplaces.document")
post_save.connect(_conv, sender=Conversation, weak=False, dispatch_uid="workplaces.conversation")
post_save.connect(_msg, sender=Message, weak=False, dispatch_uid="workplaces.message")
