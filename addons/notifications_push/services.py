"""Web Push: every notification of Omni also reaches the user's browsers and phones, even with the app closed.

Nothing changes in the modules: the add-on follows the core notifications (post_save on Notification, after
commit), whoever created them, and pushes title and link to the devices the user subscribed.

RG01 — a device is subscribed only by its user, from the browser (permission asked by the browser).
RG02 — the push carries the title and the link only, never the content of the record.
RG03 — a device the push service says is gone (404 / 410) is removed; after P01 failures in a row too.
RG04 — pushes follow the user's choice: kinds muted in the notification settings are not pushed (P02 off).
RG05 — the server key pair is made once and kept; only its public part leaves the server.
"""
from __future__ import annotations

import base64
import json
import logging

from django.conf import settings as django_settings
from django.db import transaction
from django.db.models import F
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.http import JsonResponse
from django.utils import timezone

from modules.notifications.models import Notification
from omni.api import _auth
from omni.core.settings import get_setting

from .models import Subscription, VapidKey

log = logging.getLogger(__name__)


def key() -> VapidKey:
    row = VapidKey.objects.first()
    if row:
        return row
    from cryptography.hazmat.primitives import serialization
    from py_vapid import Vapid01
    v = Vapid01()
    v.generate_keys()
    pem = v.private_pem().decode()
    raw = v.public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return VapidKey.objects.create(private_pem=pem, public_key=base64.urlsafe_b64encode(raw).rstrip(b"=").decode())


def subscribe(user, data: dict, device: str = "") -> Subscription:
    keys = data.get("keys") or {}
    endpoint = str(data.get("endpoint", ""))
    if not endpoint.startswith("https://") or not keys.get("p256dh") or not keys.get("auth"):
        raise ValueError("Abonnement incomplet.")
    sub, _ = Subscription.objects.update_or_create(
        endpoint=endpoint, defaults={"user": user, "p256dh": keys["p256dh"], "auth": keys["auth"],
                                     "device": device[:200], "failures": 0})
    return sub


def _send(sub: Subscription, payload: dict) -> bool:
    from pywebpush import WebPushException, webpush
    contact = getattr(django_settings, "OMNI_PUSH_CONTACT", "mailto:admin@localhost")
    try:
        webpush(subscription_info={"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
                data=json.dumps(payload), vapid_private_key=_private(), vapid_claims={"sub": contact}, ttl=86400)
    except WebPushException as e:
        status = getattr(e.response, "status_code", 0)
        if status in (404, 410):
            sub.delete()
            return False
        Subscription.objects.filter(pk=sub.pk).update(failures=F("failures") + 1)
        log.warning("push %s: %s", sub.pk, e)
        return False
    except Exception as e:  # noqa: BLE001 — a push never breaks the business action
        Subscription.objects.filter(pk=sub.pk).update(failures=F("failures") + 1)
        log.warning("push %s: %s", sub.pk, e)
        return False
    Subscription.objects.filter(pk=sub.pk).update(failures=0, last_sent_at=timezone.now())
    return True


def _private():
    from py_vapid import Vapid01
    return Vapid01.from_pem(key().private_pem.encode())


def push(notification: Notification) -> int:
    n = notification
    entity_id = n.entity_id
    if get_setting("notifications_push", "respect_muted", entity=entity_id):
        from modules.notifications import settings as conf
        if n.kind in conf.muted(entity_id, n.recipient):
            return 0
    payload = {"title": n.title, "link": n.link or "/notifications", "tag": f"omni-{n.pk}"}
    sent = 0
    limit = int(get_setting("notifications_push", "max_failures", entity=entity_id) or 5)
    for sub in Subscription.objects.filter(user_id=n.recipient_id):
        if sub.failures >= limit:
            sub.delete()
            continue
        sent += _send(sub, payload)
    return sent


@receiver(post_save, sender=Notification, dispatch_uid="notifications_push")
def _on_notification(sender, instance: Notification, created: bool, **kwargs):
    if created and Subscription.objects.filter(user_id=instance.recipient_id).exists():
        transaction.on_commit(lambda: push(instance))


def _body(request) -> dict:
    try:
        return json.loads(request.body or "{}")
    except ValueError:
        return {}


def key_view(request):
    if denied := _auth(request):
        return denied
    return JsonResponse({"public_key": key().public_key})


def subscribe_view(request):
    """POST {subscription JSON of the browser} → kept; DELETE {"endpoint"} → removed."""
    if denied := _auth(request):
        return denied
    data = _body(request)
    if request.method == "DELETE":
        Subscription.objects.filter(user=request.user, endpoint=str(data.get("endpoint", ""))).delete()
        return JsonResponse({}, status=204)
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    try:
        sub = subscribe(request.user, data, request.headers.get("User-Agent", ""))
    except ValueError as e:
        return JsonResponse({"errors": {"subscription": [str(e)]}}, status=422)
    return JsonResponse({"id": sub.pk, "devices": Subscription.objects.filter(user=request.user).count()},
                        status=201)


def test_view(request):
    """POST → a test notification pushed to the user's devices."""
    if denied := _auth(request):
        return denied
    sent = sum(_send(s, {"title": "Omni : notifications actives sur cet appareil", "link": "/notifications"})
               for s in Subscription.objects.filter(user=request.user))
    return JsonResponse({"sent": sent})
