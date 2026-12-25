"""SMS / WhatsApp: copy of notifications (P02, P03) and a send() other modules use to reach a customer."""
from __future__ import annotations

import logging
import re

from django.conf import settings as django_settings
from django.core.exceptions import ValidationError
from django.utils import timezone

from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import OutboundMessage
from .providers import PROVIDERS, ProviderError

NAME = "notifications_sms_whatsapp"
MAX_ATTEMPTS = 3
logger = logging.getLogger("omni.notifications.sms")


def conf(key: str, entity_id: int, user=None):
    return get_setting(NAME, key, entity=entity_id, user=user)


def normalize(phone: str, entity_id: int) -> str:
    """Accepts spaces, dots, dashes, 00 or + prefix; adds the default country code (P04) to local numbers."""
    raw = (phone or "").strip()
    digits = re.sub(r"\D", "", raw)
    if raw.startswith("+"):
        pass
    elif digits.startswith("00"):
        digits = digits[2:]
    else:
        cc = re.sub(r"\D", "", str(conf("country_code", entity_id) or ""))
        if cc and not digits.startswith(cc):
            digits = cc + digits
    if not 8 <= len(digits) <= 15:
        raise ValidationError("Numéro de téléphone invalide.")
    return "+" + digits


def _deliver(msg: OutboundMessage) -> OutboundMessage:
    provider = PROVIDERS[msg.provider]
    msg.attempts += 1
    try:
        if msg.channel not in provider.channels:
            raise ProviderError(f"{msg.provider} n'envoie pas de messages {msg.channel}")
        msg.provider_ref = provider.send(msg.channel, msg.phone, msg.body)[:80]
        msg.status, msg.error, msg.sent_at = "sent", "", timezone.now()
    except ProviderError as e:
        msg.status, msg.error = "failed", str(e)[:300]
        logger.warning("sms %s failed: %s", msg.pk, msg.error)
    msg.save(update_fields=["attempts", "provider_ref", "status", "error", "sent_at"])
    return msg


def send(*, entity_id: int, phone: str, body: str, channel: str = "sms", recipient=None, notification=None,
         source: str = "", actor=None) -> OutboundMessage:
    """Queue and send one message now. Never raises on a provider failure: the outbox keeps it for a retry."""
    if channel not in ("sms", "whatsapp"):
        raise ValidationError("Canal inconnu.")
    body = " ".join((body or "").split())
    if not body:
        raise ValidationError("Message vide.")
    msg = OutboundMessage.objects.create(
        entity_id=entity_id, recipient=recipient, notification=notification, channel=channel,
        phone=normalize(phone, entity_id), body=body[:480], provider=str(conf("provider", entity_id) or "demo"),
        source=source[:60], created_by=actor)
    return _deliver(msg)


def _link(path: str) -> str:
    base = str(getattr(django_settings, "OMNI_FRONTEND_URL", "http://localhost:3000")).rstrip("/")
    return f"{base}{path}" if path else ""


def on_notification(*, notification) -> OutboundMessage | None:
    """Channel hooked into notifications.deliver: only for users who chose SMS or WhatsApp and gave a number."""
    n = notification
    if not is_enabled(NAME, n.entity_id):
        return None
    user = n.recipient
    channel = conf("channel", n.entity_id, user)
    phone = conf("phone", n.entity_id, user)
    if channel not in ("sms", "whatsapp") or not phone:
        return None
    try:
        return send(entity_id=n.entity_id, phone=phone, body=f"{n.title} {_link(n.link)}", channel=channel,
                    recipient=user, notification=n, source="notifications")
    except ValidationError:
        logger.warning("sms skipped for user %s: invalid phone", user.pk)
        return None


def retry_failed() -> int:
    """Scheduled task: resend failed messages of the last 24 h, at most MAX_ATTEMPTS times."""
    since = timezone.now() - timezone.timedelta(hours=24)
    done = 0
    for msg in OutboundMessage.objects.filter(status="failed", attempts__lt=MAX_ATTEMPTS, created_at__gte=since):
        _deliver(msg)
        done += 1
    return done
