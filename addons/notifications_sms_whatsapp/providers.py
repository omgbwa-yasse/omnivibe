"""Senders. Keys come only from the server environment; a missing key is an error, never a silent success."""
from __future__ import annotations

import base64
import json
import os
import urllib.parse
import urllib.request
import uuid


class ProviderError(Exception):
    pass


def _env(*names: str) -> list[str]:
    values = [os.environ.get(n, "") for n in names]
    missing = [n for n, v in zip(names, values, strict=True) if not v]
    if missing:
        raise ProviderError("variables d'environnement manquantes : " + ", ".join(missing))
    return values


def _post(url: str, data: bytes, headers: dict) -> dict:
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:  # noqa: S310 — fixed https hosts
            return json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise ProviderError(f"HTTP {e.code} : {e.read()[:200].decode(errors='replace')}") from e
    except OSError as e:
        raise ProviderError(str(e)) from e


class Demo:
    """Sends nothing: the message only lands in the outbox, marked sent."""
    channels = ("sms", "whatsapp")

    def send(self, channel: str, phone: str, body: str) -> str:
        return "DEMO-" + uuid.uuid4().hex[:10].upper()


class Twilio:
    channels = ("sms", "whatsapp")

    def send(self, channel: str, phone: str, body: str) -> str:
        sid, token = _env("OMNI_TWILIO_SID", "OMNI_TWILIO_TOKEN")
        if channel == "whatsapp":
            sender, = _env("OMNI_TWILIO_WHATSAPP_FROM")
            sender, phone = f"whatsapp:{sender}", f"whatsapp:{phone}"
        else:
            sender, = _env("OMNI_TWILIO_FROM")
        auth = base64.b64encode(f"{sid}:{token}".encode()).decode()
        out = _post(f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
                    urllib.parse.urlencode({"From": sender, "To": phone, "Body": body}).encode(),
                    {"Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded"})
        return str(out.get("sid", ""))


class AfricasTalking:
    channels = ("sms",)

    def send(self, channel: str, phone: str, body: str) -> str:
        user, key = _env("OMNI_AT_USERNAME", "OMNI_AT_API_KEY")
        data = {"username": user, "to": phone, "message": body}
        if os.environ.get("OMNI_AT_SENDER"):
            data["from"] = os.environ["OMNI_AT_SENDER"]
        host = "api.sandbox.africastalking.com" if user == "sandbox" else "api.africastalking.com"
        out = _post(f"https://{host}/version1/messaging", urllib.parse.urlencode(data).encode(),
                    {"apiKey": key, "Accept": "application/json",
                     "Content-Type": "application/x-www-form-urlencoded"})
        rec = (out.get("SMSMessageData", {}).get("Recipients") or [{}])[0]
        if rec.get("status") not in ("Success", None):
            raise ProviderError(str(rec.get("status")))
        return str(rec.get("messageId", ""))


class WhatsAppCloud:
    channels = ("whatsapp",)

    def send(self, channel: str, phone: str, body: str) -> str:
        token, phone_id = _env("OMNI_WHATSAPP_TOKEN", "OMNI_WHATSAPP_PHONE_ID")
        out = _post(f"https://graph.facebook.com/v20.0/{phone_id}/messages",
                    json.dumps({"messaging_product": "whatsapp", "to": phone.lstrip("+"), "type": "text",
                                "text": {"body": body}}).encode(),
                    {"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        return str((out.get("messages") or [{}])[0].get("id", ""))


PROVIDERS = {"demo": Demo(), "twilio": Twilio(), "africastalking": AfricasTalking(), "whatsapp_cloud": WhatsAppCloud()}
