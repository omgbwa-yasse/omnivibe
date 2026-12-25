"""Customs systems. `demo` moves one step at each check (registered, assessed with Omni's amount, released);
`sydonia` and `guce` post the XML to the address the administration gives and read its XML or JSON answer.
Both were written for the generic exchange (message in, registration number and status out) and must be
set up with the customs administration's own test server before production."""
from __future__ import annotations

import uuid
import xml.etree.ElementTree as ET
from decimal import Decimal

import requests

from addons.connectors.services import Provider, ProviderError, env

TIMEOUT = 60
STATUS = {"registered": "registered", "enregistree": "registered", "assessed": "assessed", "liquidee": "assessed",
          "released": "released", "bae": "released", "bon_a_enlever": "released", "rejected": "rejected",
          "rejetee": "rejected"}


class Demo(Provider):
    code, label, demo = "demo", "Démonstration (douane simulée)", True

    def submit(self, xml: str) -> str:
        return f"C-{uuid.uuid4().hex[:6].upper()}"

    def status(self, sub) -> dict:
        step = sub.demo_step
        if step <= 0:
            return {"status": "registered", "note": "Déclaration enregistrée (démonstration)."}
        if step == 1:
            return {"status": "assessed", "total": str(sub.declaration.total),
                    "note": "Liquidée par le vérificateur (démonstration)."}
        return {"status": "released", "release_number": f"BAE-{sub.ref[2:]}", "note": "Bon à enlever délivré."}


def _answer(r) -> dict:
    """Read {ref, status, total, release_number, reason} from a JSON or XML answer."""
    if r.status_code >= 400:
        raise ProviderError(f"Le système douanier a répondu {r.status_code}.")
    if "json" in r.headers.get("Content-Type", ""):
        d = r.json()
    else:
        try:
            root = ET.fromstring(r.content)
        except ET.ParseError:
            raise ProviderError("Réponse de la douane illisible.") from None
        d = {c.tag.lower(): (c.text or "").strip() for c in root.iter()}
    raw = str(d.get("status", "")).lower().replace(" ", "_")
    out = {"ref": d.get("ref") or d.get("registration_number") or d.get("reference") or "",
           "status": STATUS.get(raw, raw or "registered"), "note": d.get("message") or d.get("note") or "",
           "release_number": d.get("release_number") or d.get("bae") or "", "reason": d.get("reason") or ""}
    if d.get("total"):
        out["total"] = str(Decimal(str(d["total"])))
    return out


class Sydonia(Provider):
    code, label = "sydonia", "Sydonia (ASYCUDA World)"
    env = ("OMNI_SYDONIA_URL", "OMNI_SYDONIA_USER", "OMNI_SYDONIA_PASSWORD")

    def _auth(self):
        return (env("OMNI_SYDONIA_USER"), env("OMNI_SYDONIA_PASSWORD"))

    def submit(self, xml: str) -> str:
        r = requests.post(env("OMNI_SYDONIA_URL").rstrip("/") + "/declarations", data=xml.encode(), auth=self._auth(),
                          headers={"Content-Type": "application/xml"}, timeout=TIMEOUT)
        ref = _answer(r)["ref"]
        if not ref:
            raise ProviderError("La douane n'a pas rendu de numéro d'enregistrement.")
        return ref

    def status(self, sub) -> dict:
        return _answer(requests.get(f"{env('OMNI_SYDONIA_URL').rstrip('/')}/declarations/{sub.ref}",
                                    auth=self._auth(), timeout=TIMEOUT))

    def ping(self, entity_id: int) -> str:
        r = requests.get(env("OMNI_SYDONIA_URL"), auth=self._auth(), timeout=TIMEOUT)
        return f"Sydonia répond (HTTP {r.status_code})."


class Guce(Provider):
    code, label, env = "guce", "Guichet unique (GUCE)", ("OMNI_GUCE_URL", "OMNI_GUCE_TOKEN")

    def _h(self) -> dict:
        return {"Authorization": f"Bearer {env('OMNI_GUCE_TOKEN')}"}

    def submit(self, xml: str) -> str:
        r = requests.post(env("OMNI_GUCE_URL").rstrip("/") + "/dossiers/declarations", data=xml.encode(),
                          headers={**self._h(), "Content-Type": "application/xml"}, timeout=TIMEOUT)
        ref = _answer(r)["ref"]
        if not ref:
            raise ProviderError("Le GUCE n'a pas rendu de numéro de dossier.")
        return ref

    def status(self, sub) -> dict:
        return _answer(requests.get(f"{env('OMNI_GUCE_URL').rstrip('/')}/dossiers/declarations/{sub.ref}",
                                    headers=self._h(), timeout=TIMEOUT))

    def ping(self, entity_id: int) -> str:
        r = requests.get(env("OMNI_GUCE_URL"), headers=self._h(), timeout=TIMEOUT)
        return f"Le GUCE répond (HTTP {r.status_code})."


PROVIDERS = {"demo": Demo(), "sydonia": Sydonia(), "guce": Guce()}
