"""Services of module 5: deliver, read, purge (docs/04-activites.md, A01–A05)."""
from __future__ import annotations

import datetime as dt
import logging
from functools import partial

from django.conf import settings as django_settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound

from . import settings as conf
from .models import Notification
from .rules import Rule

logger = logging.getLogger("omni.notifications")

# Extra delivery channels registered by add-ons (SMS, WhatsApp, push): fn(notification=...) after commit.
CHANNELS: list = []


def _frontend_url() -> str:
    return str(getattr(django_settings, "OMNI_FRONTEND_URL", "http://localhost:3000")).rstrip("/")


@transaction.atomic
def deliver(*, rule: Rule, payload: dict) -> list[Notification]:
    """A01 — one notification per recipient, except the actor and users who muted the rule (P02)."""
    if not rule.applies(payload):
        return []
    entity_id = payload["entity_id"]
    recipients = set(rule.recipients(payload)) - {payload.get("actor_id")}
    if not recipients:
        return []
    users = get_user_model().objects.filter(pk__in=recipients, is_active=True)
    title, link = str(rule.title(payload)), rule.link(payload)
    params = {k: payload[k] for k in ("number",) if k in payload}
    created = []
    for user in users:
        if rule.code in conf.muted(entity_id, user):
            continue
        n = Notification.objects.create(
            entity_id=entity_id, recipient=user, kind=rule.code, event=rule.event, title=title[:200],
            params=params, link=link, object_type=rule.object_type, object_id=str(payload.get(rule.object_key, "")))
        created.append(n)
        if user.email and conf.email_enabled(entity_id, user):
            transaction.on_commit(partial(send_email, notification=n))
        for channel in CHANNELS:
            transaction.on_commit(partial(channel, notification=n))
    return created


def send_email(*, notification: Notification) -> bool:
    """A02 — email copy (P01). A failure is logged and never breaks the business action."""
    n = notification
    try:
        send_mail(subject=n.title, message=f"{n.title}\n\n{_frontend_url()}{n.link}",
                  from_email=None, recipient_list=[n.recipient.email])
    except Exception:  # noqa: BLE001 — SMTP down: in-app notification still exists
        logger.exception("email failed for notification %s", n.pk)
        return False
    Notification.objects.filter(pk=n.pk).update(emailed_at=timezone.now())
    return True


def mark_read(*, actor, notification_id: int) -> Notification:
    """A03 — only the recipient can mark a notification as read."""
    n = Notification.objects.filter(pk=notification_id, recipient=actor).first()
    if n is None:
        raise NotFound()
    if n.read_at is None:
        n.read_at = timezone.now()
        n.save(update_fields=["read_at"])
    return n


def mark_all_read(*, actor) -> int:
    """A04."""
    return Notification.objects.filter(recipient=actor, read_at__isnull=True).update(read_at=timezone.now())


def purge(*, now: dt.datetime | None = None) -> int:
    """A05 — delete read notifications older than P03 days (per entity)."""
    now = now or timezone.now()
    total = 0
    for entity_id in Notification.objects.filter(read_at__isnull=False).values_list("entity_id", flat=True).distinct():
        limit = now - dt.timedelta(days=conf.retention_days(entity_id))
        total += Notification.objects.filter(entity_id=entity_id, read_at__lt=limit).delete()[0]
    return total
