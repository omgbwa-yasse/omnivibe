"""Outgoing webhooks (module 7).

Every bus event of an entity is sent to that entity's active webhooks that want it, as
`POST <url>` with a JSON body and an HMAC-SHA256 signature:

    X-Omni-Event: mail.assigned            X-Omni-Delivery: <uuid>
    X-Omni-Timestamp: 1764441600           X-Omni-Signature: sha256=<hex HMAC(secret, "<timestamp>.<body>")>

Security: https only (http with OMNI_WEBHOOKS_ALLOW_HTTP=1); the host is resolved and every
private, loopback, link-local or reserved address is refused (SSRF), and the connection goes to
the address that was checked (no DNS rebinding); redirects are not followed; 5 s timeout.
A failed delivery is retried after 1 min, 5 min, 30 min, 2 h, 12 h, then marked failed.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import http.client
import ipaddress
import json
import logging
import os
import secrets
import socket
import ssl
import threading
import time
from urllib.parse import urljoin, urlsplit

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.permissions import ensure_perm
from omni.core.secrets import decrypt_json, encrypt_json

from .models import Delivery, Webhook

logger = logging.getLogger("omni.webhooks")
PERM = "api.manage_webhooks"
TIMEOUT = 5
BACKOFF = [60, 300, 1800, 7200, 43200]          # seconds before attempts 2..6


def _flag(name: str) -> bool:
    return os.environ.get(name, "0") == "1" or bool(getattr(settings, name, False))


# ---- URL safety ---------------------------------------------------------------------------------

def check_url(url: str) -> None:
    """Static checks at save time (scheme, host, credentials)."""
    parts = urlsplit(url)
    allowed = {"https", "http"} if _flag("OMNI_WEBHOOKS_ALLOW_HTTP") else {"https"}
    if parts.scheme not in allowed or not parts.hostname:
        raise ValidationError({"url": [_("Enter an https:// address.")]})
    if parts.username or parts.password:
        raise ValidationError({"url": [_("The address cannot contain a user name or password.")]})


def resolve_public(host: str, port: int) -> str:
    """First address of `host` if every address is public; ValueError otherwise."""
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    addresses = {str(info[4][0]) for info in infos}
    if not addresses:
        raise ValueError("no address")
    if not _flag("OMNI_WEBHOOKS_ALLOW_PRIVATE"):
        for a in addresses:
            ip = ipaddress.ip_address(a.split("%")[0])
            if not ip.is_global or ip.is_multicast:
                raise ValueError(f"internal address refused ({ip})")
    return sorted(addresses)[0]


class _PinnedHTTPS(http.client.HTTPSConnection):
    """Connects to the checked address while TLS still verifies the real host name."""

    def __init__(self, host: str, ip: str, port: int, timeout: float):
        super().__init__(host, port, timeout=timeout, context=ssl.create_default_context())
        self._ip = ip

    def connect(self) -> None:
        sock = socket.create_connection((self._ip, self.port), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)  # type: ignore[attr-defined]


class _PinnedHTTP(http.client.HTTPConnection):
    def __init__(self, host: str, ip: str, port: int, timeout: float):
        super().__init__(host, port, timeout=timeout)
        self._ip = ip

    def connect(self) -> None:
        self.sock = socket.create_connection((self._ip, self.port), self.timeout)


def post(url: str, body: bytes, headers: dict[str, str]) -> int:
    """POST without following redirects; returns the HTTP status (raises on network errors)."""
    check_url(url)
    parts = urlsplit(url)
    port = parts.port or (443 if parts.scheme == "https" else 80)
    ip = resolve_public(parts.hostname or "", port)
    cls = _PinnedHTTPS if parts.scheme == "https" else _PinnedHTTP
    conn = cls(parts.hostname or "", ip, port, TIMEOUT)
    try:
        path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
        conn.request("POST", path, body=body, headers=headers)
        return conn.getresponse().status
    finally:
        conn.close()


def download(url: str, max_bytes: int) -> bytes:
    """GET a public file under the same rules; redirects are followed (3 at most) and checked again each time."""
    for _hop in range(4):
        check_url(url)
        parts = urlsplit(url)
        port = parts.port or (443 if parts.scheme == "https" else 80)
        ip = resolve_public(parts.hostname or "", port)
        cls = _PinnedHTTPS if parts.scheme == "https" else _PinnedHTTP
        conn = cls(parts.hostname or "", ip, port, 15)
        try:
            conn.request("GET", (parts.path or "/") + (f"?{parts.query}" if parts.query else ""),
                         headers={"User-Agent": "Omni/1"})
            r = conn.getresponse()
            if r.status in (301, 302, 303, 307, 308) and r.headers.get("Location"):
                url = urljoin(url, r.headers["Location"])
                continue
            if r.status != 200:
                raise ValueError(f"HTTP {r.status}")
            content = r.read(max_bytes + 1)
            if len(content) > max_bytes:
                raise ValueError("file too large")
            return content
        finally:
            conn.close()
    raise ValueError("too many redirects")


# ---- signing and delivery -----------------------------------------------------------------------

def secret_of(webhook: Webhook) -> str:
    return decrypt_json(webhook.secret_encrypted)["secret"]


def sign(secret: str, timestamp: str, body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode(), timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()


def body_of(delivery: Delivery) -> bytes:
    return json.dumps({"id": str(delivery.id), "event": delivery.event,
                       "occurred_at": delivery.created_at.isoformat(),
                       "entity_id": delivery.webhook.entity_id, "data": delivery.payload},
                      separators=(",", ":"), default=str).encode()


def deliver(delivery: Delivery) -> Delivery:
    """One attempt; schedules the next one on failure."""
    body = body_of(delivery)
    ts = str(int(time.time()))
    headers = {"Content-Type": "application/json", "User-Agent": "Omni-Webhooks/1",
               "X-Omni-Event": delivery.event, "X-Omni-Delivery": str(delivery.id), "X-Omni-Timestamp": ts,
               "X-Omni-Signature": sign(secret_of(delivery.webhook), ts, body)}
    delivery.attempts += 1
    try:
        code = post(delivery.webhook.url, body, headers)
        delivery.response_code, delivery.error = code, ""
        ok = 200 <= code < 300
        if not ok:
            delivery.error = f"HTTP {code}"
    except Exception as exc:  # noqa: BLE001 — network, TLS, DNS, refused address: all retried
        ok, delivery.response_code, delivery.error = False, None, str(exc)[:500]
    if ok:
        delivery.status, delivery.delivered_at, delivery.next_attempt_at = (Delivery.Status.SUCCESS, timezone.now(),
                                                                           None)
    elif delivery.attempts > len(BACKOFF):
        delivery.status, delivery.next_attempt_at = Delivery.Status.FAILED, None
    else:
        delivery.status = Delivery.Status.PENDING
        delivery.next_attempt_at = timezone.now() + dt.timedelta(seconds=BACKOFF[delivery.attempts - 1])
    delivery.save()
    return delivery


def _send_later(ids: list) -> None:
    def run() -> None:
        from django.db import close_old_connections
        try:
            for d in Delivery.objects.filter(pk__in=ids).select_related("webhook"):
                deliver(d)
        finally:
            close_old_connections()
    if getattr(settings, "OMNI_WEBHOOKS_SYNC", False):
        run()
    elif getattr(settings, "REDIS_URL", ""):
        from .tasks import deliver_webhooks  # durable queue (Celery worker)
        deliver_webhooks.delay([str(i) for i in ids])
    else:
        threading.Thread(target=run, name="omni-webhooks", daemon=True).start()


def on_event(event: str, payload: dict) -> None:
    """Bus subscriber (after commit): queue one delivery per interested webhook, send in the background."""
    entity_id = payload.get("entity_id")
    if not entity_id:
        return
    try:
        hooks = [h for h in Webhook.objects.filter(entity_id=entity_id, is_active=True) if h.wants(event)]
        ids = [Delivery.objects.create(webhook=h, event=event, payload=payload).pk for h in hooks]
    except Exception:  # noqa: BLE001 — a webhook problem never breaks the business action
        logger.exception("webhook queueing failed for %s", event)
        return
    if ids:
        _send_later(ids)


def retry_due(now: dt.datetime | None = None) -> int:
    """Command `webhooks_retry`: attempts whose time has come."""
    now = now or timezone.now()
    due = list(Delivery.objects.filter(status=Delivery.Status.PENDING, next_attempt_at__lte=now)
               .select_related("webhook")[:200])
    for d in due:
        deliver(d)
    return len(due)


# ---- administration -----------------------------------------------------------------------------

def _events_valid(events: list[str]) -> list[str]:
    from omni.events import bus
    unknown = sorted(set(events) - set(bus.catalog))
    if unknown:
        raise ValidationError({"events": [_("Unknown event: %(names)s") % {"names": ", ".join(unknown)}]})
    return sorted(set(events))


@transaction.atomic
def create_webhook(*, actor, entity_id: int, name: str, url: str, events: list[str]) -> tuple[Webhook, str]:
    """Returns the webhook and its signing secret (shown once)."""
    ensure_perm(actor, PERM, entity_id=entity_id)
    if not name.strip():
        raise ValidationError({"name": [_("This field is required.")]})
    check_url(url)
    secret = secrets.token_urlsafe(32)
    hook = Webhook.objects.create(entity_id=entity_id, name=name.strip(), url=url, events=_events_valid(events),
                                  secret_encrypted=encrypt_json({"secret": secret}), created_by=actor)
    audit.log(actor=actor, action="webhook.created", obj=hook, data={"url": url, "events": hook.events})
    return hook, secret


@transaction.atomic
def update_webhook(*, actor, webhook: Webhook, **fields) -> Webhook:
    ensure_perm(actor, PERM, entity_id=webhook.entity_id)
    if "url" in fields:
        check_url(fields["url"])
    if "events" in fields:
        fields["events"] = _events_valid(fields["events"])
    for k, v in fields.items():
        setattr(webhook, k, v)
    webhook.save()
    audit.log(actor=actor, action="webhook.updated", obj=webhook, data={"fields": sorted(fields)})
    return webhook


@transaction.atomic
def rotate_secret(*, actor, webhook: Webhook) -> str:
    ensure_perm(actor, PERM, entity_id=webhook.entity_id)
    secret = secrets.token_urlsafe(32)
    webhook.secret_encrypted = encrypt_json({"secret": secret})
    webhook.save(update_fields=["secret_encrypted"])
    audit.log(actor=actor, action="webhook.secret_rotated", obj=webhook)
    return secret


def ping(*, actor, webhook: Webhook) -> Delivery:
    """Test delivery (event `webhook.ping`), sent now."""
    ensure_perm(actor, PERM, entity_id=webhook.entity_id)
    d = Delivery.objects.create(webhook=webhook, event="webhook.ping",
                                payload={"message": "Omni webhook test", "webhook_id": webhook.pk})
    return deliver(d)
