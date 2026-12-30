"""Connector WhatsApp Business and Meta of module 73.

Inbound: the Meta webhook (verification, X-Hub-Signature-256) → communication.receive, on the channel of the account.
Outbound: the hooks SEND_GUARDS (24-hour rule, RG-M04) and SENDERS (Graph API) of communication.services.
Statuses: sent → delivered → read, never backwards; failed keeps Meta's reason."""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import mimetypes
import os
import re
import uuid

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import emit, require

from . import providers as pv
from .models import MetaAccount, MetaMessage, MetaTemplate

NAME = "communication_meta"
PLATFORMS = {"whatsapp": "whatsapp", "facebook": "messenger", "instagram": "instagram"}
# Extension point: fn(account, "page" | "instagram", change) -> bool, for the events that are not messages (comments…).
CHANGE_HANDLERS: list = []
HUMAN_AGENT_DAYS = 7                       # Messenger / Instagram: an agent may answer for 7 days (HUMAN_AGENT tag)


def conf(key: str, entity_id: int):
    return get_setting(NAME, key, entity=entity_id)


# ── Accounts ──────────────────────────────────────────────────────────────────────────────────


def account_for(channel) -> MetaAccount | None:
    return (MetaAccount.objects.filter(is_active=True, entity_id=channel.entity_id, channel=channel).first()
            or MetaAccount.objects.filter(is_active=True, entity_id=channel.entity_id,
                                          instagram_channel=channel).first())


def _channel(entity_id: int, kind: str, code: str, name: str):
    from modules.communication.models import InboxChannel

    ch = InboxChannel.objects.filter(entity_id=entity_id, kind=kind, is_active=True).order_by("id").first()
    if ch is None:
        ch, _created = InboxChannel.objects.get_or_create(entity_id=entity_id, code=code,
                                                          defaults={"name": name, "kind": kind})
    return ch


def save_account(*, entity_id: int, data: dict, account: MetaAccount | None = None) -> MetaAccount:
    """RG-M01 — Create or change an account. Secrets are write-only: an empty value keeps the stored one."""
    from modules.communication.models import InboxChannel

    acc = account or MetaAccount(entity_id=entity_id, kind=data.get("kind") or "whatsapp")
    require(acc.kind in dict(MetaAccount.KINDS), "RG-M01", _("Unknown kind of account."), "kind")
    if acc.via_app:                       # what the login proved cannot be typed over
        data = {k: v for k, v in data.items() if k in ("name", "is_active")}
    for f in ("name", "provider", "phone_number_id", "waba_id", "display_phone", "page_id", "instagram_id"):
        if f in data:
            setattr(acc, f, str(data[f] or "").strip()[:120])
    if "is_active" in data:
        acc.is_active = data["is_active"] not in (False, "false", "0", 0)
    require(acc.provider in pv.PROVIDERS, "RG-M01", _("Unknown provider."), "provider")
    require(bool(acc.name), "RG-M01", _("Name the account."), "name")
    for f in ("phone_number_id", "waba_id", "page_id", "instagram_id"):
        require(re.fullmatch(r"\d{0,40}", getattr(acc, f)) is not None, "RG-M01", _("Digits only."), f)
    if acc.provider == "meta":
        if acc.kind == "whatsapp":
            require(bool(acc.phone_number_id and acc.waba_id), "RG-M01",
                    _("Give the phone number id and the WhatsApp Business account id."), "phone_number_id")
        else:
            require(bool(acc.page_id), "RG-M01", _("Give the page id."), "page_id")
    if data.get("channel_id"):
        acc.channel = InboxChannel.objects.filter(entity_id=entity_id, pk=data["channel_id"]).first()
        require(acc.channel is not None, "RG-M01", _("Unknown channel."), "channel_id")
    if not acc.channel_id:
        acc.channel = (_channel(entity_id, "whatsapp", "whatsapp", "WhatsApp Business") if acc.kind == "whatsapp"
                       else _channel(entity_id, "facebook", "facebook", "Page Facebook"))
    expected = "whatsapp" if acc.kind == "whatsapp" else "facebook"
    require(acc.channel.kind == expected, "RG-M01", _("The channel must be of kind %s.") % expected, "channel_id")
    if acc.kind == "page" and acc.instagram_id and not acc.instagram_channel_id:
        acc.instagram_channel = _channel(entity_id, "instagram", "instagram", "Instagram")
    clash = MetaAccount.objects.filter(is_active=True, channel=acc.channel).exclude(pk=acc.pk)
    require(not (acc.is_active and clash.exists()), "RG-M01", _("This channel already has a connected account."),
            "channel_id")
    acc.set_secrets(access_token=str(data.get("access_token") or "").strip(),
                    app_secret=str(data.get("app_secret") or "").strip())
    if acc.provider == "demo" and not acc.has_secret("app_secret"):
        acc.set_secrets(app_secret="demo-" + uuid.uuid4().hex)      # the simulator signs like Meta does
    if acc.provider == "meta":
        require(acc.has_secret("access_token") or acc.via_app and not acc.is_active, "RG-M01",
                _("Give the access token."), "access_token")
        require(acc.has_secret("app_secret") or acc.via_app, "RG-M01",
                _("Give the app secret (to check Meta's signature)."),
                "app_secret")
    acc.save()
    return acc


def test_connection(acc: MetaAccount) -> MetaAccount:
    """RG-M02 — One call to Meta with the stored token; the result is kept for the configuration check C02."""
    try:
        label = pv.provider(acc).test(acc)
        acc.test_ok, acc.test_error = True, ""
        if acc.kind == "whatsapp" and label and not acc.display_phone:
            acc.display_phone = label[-30:]
    except pv.ProviderError as e:
        acc.test_ok, acc.test_error = False, str(e)[:300]
    acc.tested_at = timezone.now()
    acc.save()
    return acc


def sync_templates(acc: MetaAccount) -> int:
    """RG-M05 — Copy the WhatsApp templates of the account (all statuses; only APPROVED ones can be sent)."""
    require(acc.kind == "whatsapp", "RG-M05", _("Templates exist only for WhatsApp."))
    try:
        rows = pv.provider(acc).templates(acc)
    except pv.ProviderError as e:
        raise ValidationError({"account": [str(e)]}) from e
    seen = set()
    for r in rows:
        body = next((c.get("text", "") for c in r.get("components", []) if c.get("type") == "BODY"), "")
        params = len(set(re.findall(r"\{\{\s*(\d+)\s*\}\}", body)))
        t, _created = MetaTemplate.objects.update_or_create(
            account=acc, name=str(r.get("name", ""))[:120], language=str(r.get("language", ""))[:12],
            defaults={"category": str(r.get("category", ""))[:20], "status": str(r.get("status", ""))[:20],
                      "body": body, "params": params})
        seen.add(t.pk)
    MetaTemplate.objects.filter(account=acc).exclude(pk__in=seen).delete()
    acc.templates_synced_at = timezone.now()
    acc.save(update_fields=["templates_synced_at", "updated_at"])
    return len(seen)


# ── Webhook ───────────────────────────────────────────────────────────────────────────────────


def verify(acc: MetaAccount, mode: str, token: str, challenge: str) -> str | None:
    """RG-M03 — Subscription check of Meta: hub.mode=subscribe and our verify token → echo the challenge."""
    if mode == "subscribe" and token and hmac.compare_digest(token, acc.verify_token):
        acc.verified_at = timezone.now()
        acc.save(update_fields=["verified_at", "updated_at"])
        return challenge
    return None


def signature(acc: MetaAccount, raw: bytes) -> str:
    return "sha256=" + hmac.new(acc.secret("app_secret").encode(), raw, hashlib.sha256).hexdigest()


def check_signature(acc: MetaAccount, raw: bytes, header: str) -> bool:
    """RG-M03 — Every event is signed by Meta with the app secret; anything else is refused."""
    return bool(header) and acc.has_secret("app_secret") and hmac.compare_digest(signature(acc, raw), header)


def public_host() -> str:
    """Public address of the server; OMNI_PUBLIC_API_URL is given with /api/v1 (see .env.example) or without."""
    base = os.environ.get("OMNI_PUBLIC_API_URL", "http://localhost:8000").rstrip("/")
    return base.removesuffix("/api/v1")


def _public_url(name: str) -> str:
    url = default_storage.url(name)
    if url.startswith("http"):
        return url[:500]
    return (public_host() + url)[:500]


def _attachment(acc: MetaAccount, *, media_id: str = "", url: str = "") -> str:
    """RG-M06 — A received file: a copy kept in Omni (P03 = copy), or Meta's link (expires)."""
    prov = pv.provider(acc)
    try:
        if media_id:
            url, content, mime = prov.media(acc, media_id)
        elif conf("media.mode", acc.entity_id) == "copy":
            content, mime = prov.download(acc, url)
        else:
            return url[:500]
        if conf("media.mode", acc.entity_id) != "copy":
            return url[:500]
        ext = mimetypes.guess_extension((mime or "").split(";")[0].strip()) or ".bin"
        name = default_storage.save(f"communication_meta/{acc.entity_id}/{uuid.uuid4().hex}{ext}", ContentFile(content))
        return _public_url(name)
    except pv.ProviderError:
        return url[:500]


LABELS = {"image": "[Image]", "video": "[Vidéo]", "audio": "[Message vocal]", "voice": "[Message vocal]",
          "document": "[Document]", "sticker": "[Autocollant]", "file": "[Fichier]", "location": "[Position]"}


def _wa_message(acc: MetaAccount, m: dict) -> tuple[str, str]:
    kind = m.get("type", "text")
    if kind == "text":
        return (m.get("text") or {}).get("body", ""), ""
    if kind in ("image", "video", "audio", "document", "sticker"):
        media = m.get(kind) or {}
        label = LABELS[kind] + (f" {media['filename']}" if media.get("filename") else "")
        body = f"{label} {media.get('caption', '')}".strip()
        return body, _attachment(acc, media_id=str(media.get("id", ""))) if media.get("id") else ""
    if kind == "location":
        loc = m.get("location") or {}
        return f"[Position] {loc.get('name', '')} {loc.get('latitude')}, {loc.get('longitude')}".strip(), ""
    if kind == "button":
        return (m.get("button") or {}).get("text", ""), ""
    if kind == "interactive":
        it = m.get("interactive") or {}
        return ((it.get("button_reply") or it.get("list_reply") or {}).get("title", "")), ""
    return f"[{kind}]", ""


def _status(acc: MetaAccount, external_id: str, status: str, error: str = "") -> int:
    """RG-M07 — sent → delivered → read, never backwards; failed keeps the reason and marks the message failed."""
    done = 0
    for mm in MetaMessage.objects.filter(account=acc, external_id=external_id).select_related("message"):
        if status == "failed":
            mm.status, mm.error = "failed", error[:300]
            msg = mm.message
            msg.delivery, msg.error = "failed", error[:255]
            msg.save(update_fields=["delivery", "error", "updated_at"])
        elif mm.status != "failed" and MetaMessage.RANK.get(status, 0) > MetaMessage.RANK.get(mm.status, 0):
            mm.status = status
        else:
            continue
        mm.save(update_fields=["status", "error", "status_at"])
        emit("communication_meta.message.status", {"entity_id": acc.entity_id, "message_id": mm.message_id,
                                                   "status": mm.status})
        done += 1
    return done


def handle(acc: MetaAccount, data: dict, names: dict | None = None) -> dict:
    """F-M01 — One webhook call of Meta: messages into the inbox, statuses onto the sent messages. `names` (simulator
    only) stands for the profile lookup of Messenger and Instagram."""
    from modules.communication import services as com

    counts = {"messages": 0, "statuses": 0, "ignored": 0}
    obj = data.get("object")
    for entry in data.get("entry") or []:
        if obj == "whatsapp_business_account" and acc.kind == "whatsapp":
            for change in entry.get("changes") or []:
                value = change.get("value") or {}
                meta_id = str((value.get("metadata") or {}).get("phone_number_id", ""))
                if acc.phone_number_id and meta_id and meta_id != acc.phone_number_id:
                    counts["ignored"] += 1
                    continue
                names = {c.get("wa_id"): (c.get("profile") or {}).get("name", "") for c in value.get("contacts") or []}
                for m in value.get("messages") or []:
                    body, attachment = _wa_message(acc, m)
                    sender = str(m.get("from", ""))
                    com.receive(channel=acc.channel, address="+" + sender.lstrip("+"), body=body or "[message]",
                                name=names.get(sender, "")[:150], external_id=str(m.get("id", ""))[:120],
                                attachment_url=attachment)
                    counts["messages"] += 1
                for st in value.get("statuses") or []:
                    err = "; ".join(f"{e.get('code', '')} {e.get('title') or e.get('message', '')}".strip()
                                    for e in st.get("errors") or [])
                    counts["statuses"] += _status(acc, str(st.get("id", "")), str(st.get("status", "")), err)
        elif obj in ("page", "instagram") and acc.kind == "page":
            for change in entry.get("changes") or []:
                done = [h(acc, obj, change) for h in CHANGE_HANDLERS]
                key = "changes" if any(done) else "ignored"
                counts[key] = counts.get(key, 0) + 1
            if not entry.get("messaging"):
                continue
            channel = acc.instagram_channel if obj == "instagram" else acc.channel
            prefix = "ig:" if obj == "instagram" else "fb:"
            if channel is None:
                counts["ignored"] += 1
                continue
            for ev in entry.get("messaging") or []:
                sender = str((ev.get("sender") or {}).get("id", ""))
                if m := ev.get("message"):
                    if m.get("is_echo"):                          # our own answers, sent by Omni or from Meta
                        counts["ignored"] += 1
                        continue
                    parts, attachment = [m.get("text", "")], ""
                    for a in m.get("attachments") or []:
                        parts.append(LABELS.get(a.get("type", ""), "[Fichier]"))
                        if not attachment and (url := (a.get("payload") or {}).get("url")):
                            attachment = _attachment(acc, url=str(url))
                    name = (names or {}).get(sender, "")
                    if not name:
                        try:
                            name = pv.provider(acc).profile_name(acc, sender)
                        except pv.ProviderError:
                            pass
                    com.receive(channel=channel, address=prefix + sender, body=" ".join(p for p in parts if p),
                                name=name[:150], external_id=str(m.get("mid", ""))[:120], attachment_url=attachment)
                    counts["messages"] += 1
                for mid in (ev.get("delivery") or {}).get("mids") or []:
                    counts["statuses"] += _status(acc, str(mid), "delivered")
                if watermark := (ev.get("read") or {}).get("watermark"):
                    when = dt.datetime.fromtimestamp(int(watermark) / 1000, tz=dt.timezone.utc)
                    for mm in MetaMessage.objects.filter(
                            account=acc, message__conversation__customer_address=prefix + sender,
                            message__created_at__lte=when).exclude(status__in=("read", "failed")):
                        counts["statuses"] += _status(acc, mm.external_id, "read")
        else:
            counts["ignored"] += 1
    acc.last_event_at = timezone.now()
    acc.save(update_fields=["last_event_at", "updated_at"])
    return counts


# ── Outbound (hooks of communication.services) ───────────────────────────────────────────────


def window(conv) -> dict:
    """RG-M04 — Free answer window: P01 hours after the customer's last message on WhatsApp; 24 h then up to 7 days
    with the HUMAN_AGENT tag on Messenger and Instagram."""
    last = conv.last_inbound_at
    kind = conv.channel.kind
    hours = int(conf("whatsapp.window_hours", conv.entity_id)) if kind == "whatsapp" else 24
    now = timezone.now()
    ends = last + dt.timedelta(hours=hours) if last else None
    agent_ends = last + dt.timedelta(days=HUMAN_AGENT_DAYS) if last and kind != "whatsapp" else None
    return {"open": bool(ends and now < ends), "ends_at": ends, "agent_until": agent_ends,
            "agent_open": bool(agent_ends and now < agent_ends)}


def guard_window(conv, data: dict) -> None:
    if conv.channel.kind not in PLATFORMS or account_for(conv.channel) is None or isinstance((data or {}).get("meta_template"), MetaTemplate):
        return
    w = window(conv)
    if conv.channel.kind == "whatsapp":
        require(w["open"], "RG-M04", _("More than %(h)s hours since the customer's last message: WhatsApp only "
                                      "accepts an approved template.") % {"h": conf("whatsapp.window_hours",
                                                                                    conv.entity_id)})
    else:
        require(w["open"] or w["agent_open"], "RG-M04",
                _("More than 7 days since the customer's last message: Meta no longer accepts an answer."))


def _recipient(conv) -> str:
    addr = conv.customer_address
    if conv.channel.kind == "whatsapp":
        return re.sub(r"\D", "", addr)
    return addr.split(":", 1)[1] if ":" in addr else addr


def send_outbound(conv, msg, data: dict) -> bool:
    """F-M02 — The answer leaves through Meta. Returns False (not ours) when the channel has no connected account."""
    if conv.channel.kind not in PLATFORMS:
        return False
    acc = account_for(conv.channel)
    if acc is None:
        return False
    prov, to, template = pv.provider(acc), _recipient(conv), ""
    try:
        if conv.channel.kind == "whatsapp":
            if isinstance(t := data.get("meta_template"), MetaTemplate):
                template = t.name
                ref = prov.send_template(acc, to, t.name, t.language, list(data.get("meta_params") or []))
            else:
                ref = prov.send_text(acc, to, msg.body)
            if conf("whatsapp.read_receipts", acc.entity_id):
                _read_last(acc, conv, prov)
        else:
            tag = "" if window(conv)["open"] else "HUMAN_AGENT"
            ref = prov.send_text(acc, to, msg.body, platform=PLATFORMS[conv.channel.kind], tag=tag)
        require(bool(ref), "RG-M02", _("Meta did not return a message id."))
        msg.delivery, msg.error, msg.external_id = "sent", "", ref[:120]
        MetaMessage.objects.create(entity_id=conv.entity_id, account=acc, message=msg, external_id=ref[:160],
                                   template=template)
    except (pv.ProviderError, ValidationError) as e:
        msg.delivery, msg.error = "failed", str(getattr(e, "messages", [e])[0])[:255]
    msg.save(update_fields=["delivery", "error", "external_id", "updated_at"])
    return True


def _read_last(acc: MetaAccount, conv, prov) -> None:
    last = conv.messages.filter(direction="in").exclude(external_id="").order_by("-created_at").first()
    if last:
        try:
            prov.mark_read(acc, last.external_id)
        except pv.ProviderError:
            pass                                    # a read receipt never blocks the answer


def render(t: MetaTemplate, params: list[str]) -> str:
    return re.sub(r"\{\{\s*(\d+)\s*\}\}", lambda m: params[int(m.group(1)) - 1] if int(m.group(1)) <= len(params)
                  else m.group(0), t.body)


def send_template(conv, actor, *, template: str, params: list[str]):
    """F-M03 — Outside the 24-hour window: an approved template, its variables filled in."""
    from modules.communication import services as com

    require(conv.channel.kind == "whatsapp", "RG-M05", _("Templates exist only for WhatsApp."))
    acc = account_for(conv.channel)
    require(acc is not None, "RG-M05", _("No WhatsApp account is connected to this channel."))
    name, _sep, lang = (template or "").partition("|")
    t = MetaTemplate.objects.filter(account=acc, name=name, **({"language": lang} if lang else {})).first()
    require(t is not None, "RG-M05", _("Unknown template."), "template")
    require(t.status == "APPROVED", "RG-M05", _("This template is not approved by Meta (%s).") % t.status, "template")
    params = [str(p).strip()[:500] for p in params or []]
    require(len(params) == t.params and all(params), "RG-M05",
            _("This template has %d variable(s) to fill in.") % t.params, "params")
    return com.reply(conv, actor, {"text": render(t, params), "meta_template": t, "meta_params": params})


def conversation_info(conv) -> dict:
    acc = account_for(conv.channel) if conv.channel.kind in PLATFORMS else None
    if acc is None:
        return {"connected": False}
    w = window(conv)
    statuses = dict(MetaMessage.objects.filter(message__conversation=conv).values_list("message_id", "status"))
    templates = [{"key": f"{t.name}|{t.language}", "name": t.name, "language": t.language, "body": t.body,
                  "params": t.params} for t in acc.templates.filter(status="APPROVED")] \
        if conv.channel.kind == "whatsapp" else []
    return {"connected": True, "account": acc.name, "provider": acc.provider, "kind": conv.channel.kind,
            "window_open": w["open"], "window_ends_at": w["ends_at"].isoformat() if w["ends_at"] else None,
            "agent_open": w["agent_open"], "statuses": {str(k): v for k, v in statuses.items()},
            "templates": templates}


# ── Simulator (demo accounts) ─────────────────────────────────────────────────────────────────


def simulate(acc: MetaAccount, *, text: str = "", sender: str = "", name: str = "", platform: str = "",
             statuses: bool = False) -> dict:
    """F-M04 — For a demo account: build the very payload Meta would send, sign it, and pass it to the webhook."""
    require(acc.provider == "demo", "RG-M08", _("The simulator only works with a demonstration account."))
    if acc.kind == "page" and statuses and not text and not platform:      # Messenger then Instagram
        a = simulate(acc, statuses=True, platform="messenger")
        b = simulate(acc, statuses=True, platform="instagram")
        return {k: a[k] + b[k] for k in a}
    now = int(timezone.now().timestamp())
    if acc.kind == "whatsapp":
        value: dict = {"messaging_product": "whatsapp",
                       "metadata": {"display_phone_number": acc.display_phone, "phone_number_id": acc.phone_number_id}}
        if text:
            wa = re.sub(r"\D", "", sender) or "237699000000"
            value["contacts"] = [{"profile": {"name": name or "Client WhatsApp"}, "wa_id": wa}]
            value["messages"] = [{"from": wa, "id": "wamid.SIM" + uuid.uuid4().hex[:20].upper(), "timestamp": str(now),
                                  "type": "text", "text": {"body": text}}]
        if statuses:
            value["statuses"] = [{"id": mm.external_id, "status": st, "timestamp": str(now)}
                                 for mm in MetaMessage.objects.filter(account=acc).exclude(status__in=("read", "failed"))
                                 for st in ("delivered", "read")]
        data = {"object": "whatsapp_business_account", "entry": [{"id": acc.waba_id, "changes": [
            {"field": "messages", "value": value}]}]}
    else:
        obj = "instagram" if platform == "instagram" else "page"
        events = []
        psid = re.sub(r"\D", "", sender) or "6100000000001"
        if text:
            events.append({"sender": {"id": psid}, "recipient": {"id": acc.page_id}, "timestamp": now * 1000,
                           "message": {"mid": "m_SIM" + uuid.uuid4().hex[:20], "text": text}})
        if statuses:                                       # a read receipt for every customer still waiting one
            prefix = "ig:" if obj == "instagram" else "fb:"
            waiting = MetaMessage.objects.filter(account=acc, message__conversation__customer_address__startswith=prefix) \
                .exclude(status__in=("read", "failed")).values_list("message__conversation__customer_address", flat=True)
            for addr in sorted(set(waiting)):
                events.append({"sender": {"id": addr.split(":", 1)[1]}, "recipient": {"id": acc.page_id},
                               "timestamp": now * 1000, "read": {"watermark": (now + 1) * 1000}})
        data = {"object": obj, "entry": [{"id": acc.page_id, "time": now * 1000, "messaging": events}]}
    raw = json.dumps(data).encode()
    require(check_signature(acc, raw, signature(acc, raw)), "RG-M03", "signature")
    with transaction.atomic():
        return handle(acc, json.loads(raw), names={psid: name} if acc.kind == "page" and name else None)
