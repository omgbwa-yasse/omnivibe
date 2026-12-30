"""One-click connection: Facebook Login of the Omni application gives the pages (and their Instagram accounts) that
the person manages and chose in Meta's window.

The operator registers one Meta application for the whole server (environment: OMNI_META_APP_ID, OMNI_META_APP_SECRET,
OMNI_META_VERIFY_TOKEN; OMNI_META_LOGIN_CONFIG_ID for « Facebook Login for Business »). Its webhook is shared by every
connected page, so only accounts proven by this login (`via_app`) receive its events, and their identifiers are
locked."""
from __future__ import annotations

import hashlib
import hmac
import logging
import os
import urllib.parse

from django.db import transaction
from django.utils import timezone

from . import providers as pv
from .models import MetaAccount

log = logging.getLogger(__name__)
ENV = ("OMNI_META_APP_ID", "OMNI_META_APP_SECRET")
SCOPES = ("pages_show_list", "pages_read_engagement", "pages_read_user_content", "pages_manage_posts",
          "pages_manage_engagement", "pages_manage_metadata", "pages_messaging", "instagram_basic",
          "instagram_content_publish", "instagram_manage_comments", "instagram_manage_messages")
FIELDS = ("feed,messages,messaging_postbacks,message_deliveries,message_reads", "feed")   # the most, else the comments


def missing() -> list[str]:
    return [n for n in ENV if not os.environ.get(n)]


def authorize_url(redirect_uri: str, state: str) -> str:
    q = {"client_id": os.environ.get("OMNI_META_APP_ID", ""), "redirect_uri": redirect_uri, "state": state,
         "response_type": "code"}
    if config := os.environ.get("OMNI_META_LOGIN_CONFIG_ID"):
        q["config_id"] = config
    else:
        q["scope"] = ",".join(SCOPES)
    return f"https://www.facebook.com/{pv.VERSION}/dialog/oauth?{urllib.parse.urlencode(q)}"


def _token(**params) -> str:
    q = {"client_id": os.environ.get("OMNI_META_APP_ID", ""),
         "client_secret": os.environ.get("OMNI_META_APP_SECRET", ""), **params}
    out = pv.Graph()._call("GET", f"{pv.GRAPH}/oauth/access_token?{urllib.parse.urlencode(q)}", "")
    if not out.get("access_token"):
        raise pv.ProviderError("Meta n'a pas renvoyé de jeton d'accès.")
    return str(out["access_token"])


def pages(code: str, redirect_uri: str) -> list[dict]:
    """The pages chosen by the person. The long-lived user token makes page tokens that do not expire."""
    user = _token(grant_type="fb_exchange_token", fb_exchange_token=_token(code=code, redirect_uri=redirect_uri))
    url, rows = f"{pv.GRAPH}/me/accounts?fields=id,name,access_token,instagram_business_account{{id}}&limit=100", []
    for _page in range(10):
        out = pv.Graph()._call("GET", url, user)
        rows += out.get("data") or []
        url = str((out.get("paging") or {}).get("next") or "")
        if not url.startswith(pv.GRAPH + "/"):
            break
    return [r for r in rows if r.get("id") and r.get("access_token")]


def _channel(entity_id: int, kind: str, ref: str, name: str):
    """A page keeps its own channel of the inbox: the free one of this kind, else a new one."""
    from modules.communication.models import InboxChannel

    field = "channel" if kind == "facebook" else "instagram_channel"
    taken = MetaAccount.objects.filter(entity_id=entity_id, is_active=True, **{f"{field}__isnull": False})
    free = InboxChannel.objects.filter(entity_id=entity_id, kind=kind, is_active=True) \
        .exclude(pk__in=taken.values(field)).order_by("id").first()
    return free or InboxChannel.objects.get_or_create(entity_id=entity_id, code=f"{kind}-{ref}"[:30],
                                                      defaults={"name": name[:100], "kind": kind})[0]


def subscribe(acc: MetaAccount) -> bool:
    """Ask Meta to send the events of this page. Without it, the comments are still read again every 15 minutes."""
    for fields in FIELDS:
        try:
            pv.Graph()._call("POST", f"{pv.GRAPH}/{acc.page_id}/subscribed_apps?subscribed_fields={fields}",
                             pv.Graph()._token(acc), {})
            return True
        except pv.ProviderError as e:
            log.warning("Page %s not subscribed to %s: %s", acc.page_id, fields, e)
    return False


def connect(*, entity_id: int, code: str, redirect_uri: str) -> list[MetaAccount]:
    out = []
    for row in pages(code, redirect_uri):
        page, name = str(row["id"]), str(row.get("name") or row["id"])[:120]
        insta = str((row.get("instagram_business_account") or {}).get("id") or "")
        with transaction.atomic():
            acc = MetaAccount.objects.filter(entity_id=entity_id, kind="page", provider="meta", page_id=page) \
                .order_by("-is_active", "id").first() or MetaAccount(entity_id=entity_id, kind="page", page_id=page)
            acc.name, acc.provider, acc.instagram_id, acc.via_app = name, "meta", insta, True
            if not (acc.pk and acc.is_active):          # a page that comes back keeps its channel, unless it was taken
                active = MetaAccount.objects.filter(entity_id=entity_id, is_active=True)
                if not acc.channel_id or active.filter(channel=acc.channel_id).exists():
                    acc.channel = _channel(entity_id, "facebook", page, name)
                if acc.instagram_channel_id and active.filter(instagram_channel=acc.instagram_channel_id).exists():
                    acc.instagram_channel = None
            if insta and not acc.instagram_channel_id:
                acc.instagram_channel = _channel(entity_id, "instagram", insta, name)
            acc.is_active = True
            acc.set_secrets(access_token=str(row["access_token"]))
            acc.test_ok, acc.test_error, acc.tested_at = True, "", timezone.now()
            acc.save()
        acc.verified_at = timezone.now() if subscribe(acc) else None
        acc.save(update_fields=["verified_at", "updated_at"])
        out.append(acc)
    return out


def disconnect(acc: MetaAccount) -> None:
    """Forget the token; Meta stops sending the events unless another entity still uses the page."""
    others = MetaAccount.objects.filter(page_id=acc.page_id, via_app=True, is_active=True).exclude(pk=acc.pk)
    if acc.via_app and acc.has_secret("access_token") and not others.exists():
        try:
            pv.Graph()._call("DELETE", f"{pv.GRAPH}/{acc.page_id}/subscribed_apps", pv.Graph()._token(acc))
        except pv.ProviderError as e:
            log.warning("Page %s could not be unsubscribed: %s", acc.page_id, e)
    if acc.provider != "demo":
        acc.secrets_enc, acc.test_ok = "", False
    acc.is_active = False
    acc.save()


# ── Webhook of the application ────────────────────────────────────────────────────────────────


def verify(mode: str, token: str, challenge: str) -> str | None:
    mine = os.environ.get("OMNI_META_VERIFY_TOKEN", "")
    return challenge if mine and mode == "subscribe" and hmac.compare_digest(token.encode(), mine.encode()) else None


def check_signature(raw: bytes, header: str) -> bool:
    secret = os.environ.get("OMNI_META_APP_SECRET", "")
    return bool(secret) and hmac.compare_digest(
        "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest(), header or "")


def dispatch(data: dict) -> bool:
    """Give each entry to the accounts of its page. False when one failed: Meta sends the call again."""
    from django.db.models import Q

    from .services import handle

    ok, obj = True, data.get("object")
    for entry in data.get("entry") or []:
        ref = str(entry.get("id") or "")
        if not ref or obj not in ("page", "instagram"):
            continue
        for acc in MetaAccount.objects.filter(Q(page_id=ref) | Q(instagram_id=ref), kind="page", via_app=True,
                                              is_active=True):
            try:
                with transaction.atomic():
                    handle(acc, {"object": obj, "entry": [entry]})
            except Exception:  # noqa: BLE001 — one entity never stops the others
                log.exception("Webhook of page %s failed for account %s", ref, acc.pk)
                ok = False
    return ok
