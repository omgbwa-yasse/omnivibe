"""Timestamp authorities and qualified signature providers.

- Timestamp: `demo` (made on the server, no legal value) and `rfc3161` (any RFC 3161 authority over HTTP:
  OMNI_TSA_URL, optional basic auth OMNI_TSA_USER / OMNI_TSA_PASSWORD).
- Qualified signature: `demo` (the « Simuler » button plays the provider) and `yousign` (Yousign API v3,
  signature level qualified_electronic_signature, key OMNI_YOUSIGN_API_KEY). Yousign was written from its
  public documentation and must be tried in its sandbox with the customer's own key before production.
"""
from __future__ import annotations

import os
import uuid

import requests

from addons.connectors.services import Provider, ProviderError, env

from . import tsp

TIMEOUT = 30


class DemoTsa(Provider):
    code, label, demo = "demo", "Démonstration (serveur Omni)", True

    def stamp(self, req: bytes) -> bytes:
        from .models import Timestamp
        return tsp.demo_response(req, Timestamp.objects.count() + 1)


class Rfc3161(Provider):
    code, label, env = "rfc3161", "Autorité d'horodatage RFC 3161", ("OMNI_TSA_URL",)

    def stamp(self, req: bytes) -> bytes:
        user, pwd = os.environ.get("OMNI_TSA_USER"), os.environ.get("OMNI_TSA_PASSWORD")
        r = requests.post(env("OMNI_TSA_URL"), data=req, timeout=TIMEOUT,
                          headers={"Content-Type": "application/timestamp-query"},
                          auth=(user, pwd) if user else None)
        if r.status_code != 200 or "timestamp-reply" not in r.headers.get("Content-Type", ""):
            raise ProviderError(f"L'autorité d'horodatage a répondu {r.status_code}.")
        return r.content

    def ping(self, entity_id: int) -> str:
        digest = tsp.sha256(b"omni-test")
        nonce = tsp.new_nonce()
        info = tsp.read(self.stamp(tsp.request(digest, nonce)), digest, nonce)
        return f"Horodatage reçu : {info['gen_time']:%d/%m/%Y %H:%M:%S} UTC."


class DemoQualified(Provider):
    code, label, demo = "demo", "Démonstration", True

    def send(self, env_, *, pdf: bytes, filename: str, title: str, signers: list[dict], sandbox: bool) -> str:
        return f"DEMO-{uuid.uuid4().hex[:10].upper()}"

    def status(self, env_, *, sandbox: bool) -> tuple[str, bytes | None, str]:
        """(status, signed pdf or None, message); the demo answer is written on the envelope's message."""
        if env_.message == "demo:ok":
            from addons.documents_sign.models import SignatureRequest
            req = SignatureRequest.objects.get(pk=env_.request_id)
            with req.original.open("rb") as f:
                return "signed", f.read(), "Signé chez le prestataire (démonstration)."
        if env_.message == "demo:ko":
            return "declined", None, "Refusé par un signataire (démonstration)."
        return "sent", None, ""


class Yousign(Provider):
    code, label, env = "yousign", "Yousign (signature qualifiée)", ("OMNI_YOUSIGN_API_KEY",)

    def _base(self, sandbox: bool) -> str:
        return "https://api-sandbox.yousign.app/v3" if sandbox else "https://api.yousign.app/v3"

    def _h(self) -> dict:
        return {"Authorization": f"Bearer {env('OMNI_YOUSIGN_API_KEY')}"}

    def _ok(self, r):
        if r.status_code >= 400:
            raise ProviderError(f"Yousign a répondu {r.status_code}.")
        return r

    def ping(self, entity_id: int) -> str:
        from omni.core.settings import get_setting
        sandbox = get_setting("documents_sign_qualified", "sandbox", entity=entity_id)
        self._ok(requests.get(f"{self._base(sandbox)}/signature_requests?limit=1", headers=self._h(),
                              timeout=TIMEOUT))
        return "Yousign répond avec cette clé."

    def send(self, env_, *, pdf: bytes, filename: str, title: str, signers: list[dict], sandbox: bool) -> str:
        b = self._base(sandbox)
        sr = self._ok(requests.post(f"{b}/signature_requests", headers=self._h(), timeout=TIMEOUT, json={
            "name": title[:120], "delivery_mode": "email", "timezone": "Africa/Douala"})).json()
        doc = self._ok(requests.post(f"{b}/signature_requests/{sr['id']}/documents", headers=self._h(),
                                     timeout=TIMEOUT, files={"file": (filename, pdf, "application/pdf")},
                                     data={"nature": "signable_document"})).json()
        for i, s in enumerate(signers):
            first, _, last = s["name"].partition(" ")
            self._ok(requests.post(f"{b}/signature_requests/{sr['id']}/signers", headers=self._h(),
                                   timeout=TIMEOUT, json={
                "info": {"first_name": first, "last_name": last or first, "email": s["email"],
                         "phone_number": s.get("phone") or None, "locale": "fr"},
                "signature_level": "qualified_electronic_signature",
                "fields": [{"document_id": doc["id"], "type": "signature", "page": 1,
                            "x": 60 + (i % 2) * 260, "y": 680 - (i // 2) * 90}]}))
        self._ok(requests.post(f"{b}/signature_requests/{sr['id']}/activate", headers=self._h(), timeout=TIMEOUT))
        return sr["id"]

    def status(self, env_, *, sandbox: bool) -> tuple[str, bytes | None, str]:
        b = self._base(sandbox)
        sr = self._ok(requests.get(f"{b}/signature_requests/{env_.ref}", headers=self._h(), timeout=TIMEOUT)).json()
        st = sr.get("status")
        if st == "done":
            pdf = self._ok(requests.get(f"{b}/signature_requests/{env_.ref}/documents/download",
                                        headers=self._h(), timeout=TIMEOUT)).content
            return "signed", pdf, "Signé chez Yousign."
        if st in ("declined", "expired"):
            return st, None, sr.get("decline_information", {}).get("reason", "") if st == "declined" else ""
        return "sent", None, ""


TSA = {"demo": DemoTsa(), "rfc3161": Rfc3161()}
QUALIFIED = {"demo": DemoQualified(), "yousign": Yousign()}
