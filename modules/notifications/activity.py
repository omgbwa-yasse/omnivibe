"""Activity feed (module 5): listens to every record creation, change and deletion in the system —
no application is modified.

A record is logged when its model carries an ``entity`` foreign key (it belongs to an organisation). Child rows
(lines, items, logs, messages…) and technical tables are skipped so the feed stays readable."""
from __future__ import annotations

import logging

from django.db import transaction
from django.db.models.signals import post_delete, post_save

log = logging.getLogger(__name__)

SKIP_APPS = {"omni_notifications", "omni_audit", "omni_ai_assistant", "omni_ai_gateway", "omni_ai_shell",
             "omni_backups", "omni_search", "omni_statistics", "admin", "auth", "contenttypes", "sessions"}
SKIP_SUFFIXES = ("line", "lines", "item", "items", "log", "logs", "entry", "entries", "message", "event",
                 "mirror", "link", "allocation", "move", "counter", "sequence", "setting", "token", "read",
                 "attempt", "snapshot", "history", "version", "member", "membership", "assignment", "vote",
                 "reaction", "receipt", "pin", "mention", "usage")


def _wanted(model) -> bool:
    meta = model._meta
    if meta.app_label in SKIP_APPS or not meta.app_label.startswith("omni_"):
        return False
    name = meta.model_name
    if any(name.endswith(s) for s in SKIP_SUFFIXES):
        return False
    try:
        meta.get_field("entity")
    except Exception:
        return False
    return True


def _actor_id(obj):
    for f in ("created_by_id", "owner_id", "author_id", "user_id"):
        v = getattr(obj, f, None)
        if v:
            return v
    return None


def _log(sender, instance, action: str) -> None:
    if not _wanted(sender):
        return
    entity_id = getattr(instance, "entity_id", None)
    if not entity_id:
        return
    from datetime import timedelta

    from django.utils import timezone

    from .models import Activity

    app, model, pk = sender._meta.app_label.removeprefix("omni_"), sender._meta.model_name, str(instance.pk)
    label = str(instance)[:200]
    if label.endswith(f"object ({instance.pk})"):  # no readable name: technical row, left out of the feed
        return
    actor = _actor_id(instance)

    def write():
        try:
            if action == "updated":
                # A burst of changes on the same record is one line; a change right after creation adds nothing.
                recent = Activity.objects.filter(app=app, model=model, object_id=pk,
                                                 created_at__gte=timezone.now() - timedelta(minutes=10)).first()
                if recent:
                    Activity.objects.filter(pk=recent.pk).update(label=label)
                    return
            Activity.objects.create(entity_id=entity_id, app=app, model=model, action=action, object_id=pk,
                                    label=label, actor_id=actor)
        except Exception:  # the feed must never break the business operation
            log.exception("activity feed")

    transaction.on_commit(write)


def on_save(sender, instance, created, raw=False, **kwargs):
    if not raw:
        _log(sender, instance, "created" if created else "updated")


def on_delete(sender, instance, **kwargs):
    _log(sender, instance, "deleted")


def register() -> None:
    post_save.connect(on_save, dispatch_uid="omni_notifications_activity")
    post_delete.connect(on_delete, dispatch_uid="omni_notifications_activity_delete")
