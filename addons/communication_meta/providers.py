"""Meta Graph API (WhatsApp Cloud API, Messenger and Instagram messaging) and a demonstration provider.

Every call takes the account: its tokens are decrypted only here, for the time of the request."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
import uuid

# Meta keeps a version about two years: v25.0 answers until July 2028 (v20.0 ended on 24 September 2026).
VERSION = os.environ.get("OMNI_META_GRAPH_VERSION", "v25.0")
GRAPH = f"https://graph.facebook.com/{VERSION}"
PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
       b"\x00\x00\x00\rIDATx\x9cc\xf8\xff\xff?\x00\x05\xfe\x02\xfe\xa7\x9a\xa0\xa0\x00\x00\x00\x00IEND\xaeB`\x82")


class ProviderError(Exception):
    pass


class Demo:
    """Sends nothing; answers like Meta would, so that the whole flow can be tried without an account."""

    def test(self, account) -> str:
        return account.display_phone or account.name

    def send_text(self, account, to: str, body: str, *, platform: str = "whatsapp", tag: str = "") -> str:
        return ("wamid.DEMO" if platform == "whatsapp" else "m_DEMO") + uuid.uuid4().hex[:16].upper()

    def send_template(self, account, to: str, name: str, language: str, params: list[str]) -> str:
        return "wamid.DEMO" + uuid.uuid4().hex[:16].upper()

    def mark_read(self, account, message_id: str) -> None:
        return None

    def templates(self, account) -> list[dict]:
        return [{"name": "bienvenue", "language": "fr", "category": "UTILITY", "status": "APPROVED",
                 "components": [{"type": "BODY", "text": "Bonjour {{1}}, merci d'avoir contacté {{2}}. "
                                                         "Comment pouvons-nous vous aider ?"}]},
                {"name": "suivi_demande", "language": "fr", "category": "UTILITY", "status": "APPROVED",
                 "components": [{"type": "BODY", "text": "Bonjour {{1}}, nous revenons vers vous au sujet de "
                                                         "votre demande {{2}}. Répondez à ce message pour continuer."}]},
                {"name": "promo_noel", "language": "fr", "category": "MARKETING", "status": "PENDING",
                 "components": [{"type": "BODY", "text": "Profitez de nos offres de fin d'année."}]}]

    def media(self, account, media_id: str) -> tuple[str, bytes, str]:
        return f"https://lookaside.demo.meta/{media_id}", PNG, "image/png"

    def download(self, account, url: str) -> tuple[bytes, str]:
        return PNG, "image/png"

    def profile_name(self, account, user_id: str) -> str:
        return ""


class Graph:
    def _call(self, method: str, url: str, token: str, body: dict | None = None, raw: bool = False):
        data = json.dumps(body).encode() if body is not None else None
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        if data is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:  # noqa: S310 — fixed https host of Meta
                content = resp.read()
                return (content, resp.headers.get("Content-Type", "")) if raw else json.loads(content or b"{}")
        except urllib.error.HTTPError as e:
            try:
                err = json.loads(e.read() or b"{}").get("error", {})
                msg = err.get("message") or str(err)
            except ValueError:
                msg = ""
            raise ProviderError(f"Meta HTTP {e.code} : {msg}"[:300]) from e
        except OSError as e:
            raise ProviderError(str(e)[:300]) from e

    def _token(self, account) -> str:
        token = account.secret("access_token")
        if not token:
            raise ProviderError("Jeton d'accès manquant : renseignez-le dans le compte.")
        return token

    def test(self, account) -> str:
        if account.kind == "whatsapp":
            out = self._call("GET", f"{GRAPH}/{account.phone_number_id}?fields=display_phone_number,verified_name",
                             self._token(account))
            return f"{out.get('verified_name', '')} {out.get('display_phone_number', '')}".strip()
        return str(self._call("GET", f"{GRAPH}/{account.page_id}?fields=name", self._token(account)).get("name", ""))

    def send_text(self, account, to: str, body: str, *, platform: str = "whatsapp", tag: str = "") -> str:
        if platform == "whatsapp":
            out = self._call("POST", f"{GRAPH}/{account.phone_number_id}/messages", self._token(account), {
                "messaging_product": "whatsapp", "recipient_type": "individual", "to": to, "type": "text",
                "text": {"preview_url": True, "body": body}})
            return str((out.get("messages") or [{}])[0].get("id", ""))
        payload = {"recipient": {"id": to}, "message": {"text": body}}
        payload.update({"messaging_type": "MESSAGE_TAG", "tag": tag} if tag else {"messaging_type": "RESPONSE"})
        out = self._call("POST", f"{GRAPH}/{account.page_id}/messages", self._token(account), payload)
        return str(out.get("message_id", ""))

    def send_template(self, account, to: str, name: str, language: str, params: list[str]) -> str:
        template: dict = {"name": name, "language": {"code": language}}
        if params:
            template["components"] = [{"type": "body", "parameters": [{"type": "text", "text": p} for p in params]}]
        out = self._call("POST", f"{GRAPH}/{account.phone_number_id}/messages", self._token(account), {
            "messaging_product": "whatsapp", "to": to, "type": "template", "template": template})
        return str((out.get("messages") or [{}])[0].get("id", ""))

    def mark_read(self, account, message_id: str) -> None:
        self._call("POST", f"{GRAPH}/{account.phone_number_id}/messages", self._token(account),
                   {"messaging_product": "whatsapp", "status": "read", "message_id": message_id})

    def templates(self, account) -> list[dict]:
        out, url, rows = None, f"{GRAPH}/{account.waba_id}/message_templates?limit=100", []
        for _page in range(20):
            out = self._call("GET", url, self._token(account))
            rows += out.get("data", [])
            url = (out.get("paging") or {}).get("next")
            if not url or not url.startswith(GRAPH):
                break
        return rows

    def media(self, account, media_id: str) -> tuple[str, bytes, str]:
        meta = self._call("GET", f"{GRAPH}/{urllib.parse.quote(media_id)}", self._token(account))
        url = str(meta.get("url", ""))
        content, mime = self.download(account, url)
        return url, content, meta.get("mime_type") or mime

    def download(self, account, url: str) -> tuple[bytes, str]:
        host = urllib.parse.urlparse(url).hostname or ""
        if urllib.parse.urlparse(url).scheme != "https" or not (
                host.endswith(".fbsbx.com") or host.endswith(".facebook.com") or host.endswith(".fbcdn.net")
                or host.endswith(".cdninstagram.com") or host.endswith(".whatsapp.net")):
            raise ProviderError("Adresse de pièce jointe refusée : " + host)
        content, mime = self._call("GET", url, self._token(account), raw=True)
        if len(content) > 25 * 1024 * 1024:
            raise ProviderError("Pièce jointe trop lourde (25 Mo au plus).")
        return content, mime

    def profile_name(self, account, user_id: str) -> str:
        out = self._call("GET", f"{GRAPH}/{urllib.parse.quote(user_id)}?fields=name,first_name,last_name",
                         self._token(account))
        return str(out.get("name") or f"{out.get('first_name', '')} {out.get('last_name', '')}").strip()


PROVIDERS = {"demo": Demo(), "meta": Graph()}


def provider(account):
    return PROVIDERS[account.provider]
