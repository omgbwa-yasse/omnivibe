"""Subscriptions of module 16: the trigger engine listens to every event; trigger versions are kept."""

from django.db.models.signals import post_save

from omni.events import bus

from . import services as s
from .models import Trigger

bus.subscribe_all(s.on_event)


def _keep(sender, instance, **kw):
    if not kw.get("raw"):
        s.keep_version(instance)


post_save.connect(_keep, sender=Trigger, weak=False, dispatch_uid="workflows.trigger_versions")
