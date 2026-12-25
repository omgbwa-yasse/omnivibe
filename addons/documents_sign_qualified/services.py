"""Timestamp of the proofs, and the qualified signature circuit."""
from __future__ import annotations

import datetime as dt
import json
import logging

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from addons.connectors import services as conn
from addons.connectors.services import ProviderError
from addons.documents_sign import services as sign
from addons.documents_sign.models import SignatureRequest
from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from . import tsp
from .models import QualifiedEnvelope, Timestamp
from .providers import QUALIFIED, TSA

NAME = "documents_sign_qualified"
logger = logging.getLogger("omni.documents_sign_qualified")
TSA_CONNECTOR = conn.Connector(name="timestamp", label="Horodatage RFC 3161", perm="documents_sign.view_signaturerequest",  # noqa: E501
                               providers=TSA, href="/documents/signatures", addon=NAME, setting="tsa_provider")
QUAL_CONNECTOR = conn.Connector(name="qualified_signature", label="Signature qualifiée",
                                perm="documents_sign.view_signaturerequest", providers=QUALIFIED,
                                href="/documents/signatures", addon=NAME, setting="qualified_provider")


def conf(key: str, entity_id: int):
    return get_setting(NAME, key, entity=entity_id)


# ── Timestamp ─────────────────────────────────────────────────────────────────────────────────
def timestamp(data: bytes, *, entity_id: int, request_id=None) -> Timestamp:
    """Timestamp `data` (its SHA-256) with the entity's authority; the token is checked and kept."""
    p = TSA_CONNECTOR.provider(entity_id)
    digest, nonce = tsp.sha256(data), tsp.new_nonce()
    with conn.call("timestamp", entity_id, "horodater", provider=p.code) as note:
        resp = p.stamp(tsp.request(digest, nonce))
        try:
            info = tsp.read(resp, digest, nonce)
        except tsp.TspError as e:
            raise ProviderError(str(e)) from None
        note["detail"] = f"jeton {info['serial']} du {info['gen_time']:%d/%m/%Y %H:%M:%S}"
    return Timestamp.objects.create(request_id=request_id, entity_id=entity_id, provider=p.code,
                                    sha256=digest.hex(), gen_time=info["gen_time"], serial=info["serial"],
                                    tsa=tsp.tsa_subject(resp), token=resp, demo=info["demo"])


def _summary(t: Timestamp) -> dict:
    return {"sha256": t.sha256, "date_utc": t.gen_time.isoformat(), "serial": t.serial, "provider": t.provider,
            "tsa": t.tsa, "demo": t.demo, "fichier": "journal.json",
            "verification": "openssl ts -verify -data journal.json -in horodatage.tsr -CAfile <chaîne de l'autorité>"
            if not t.demo else "Jeton de démonstration, sans valeur probante."}


def proof_extra(req: SignatureRequest, journal: bytes) -> dict:
    """documents_sign.PROOF_EXTRAS: add horodatage.tsr and horodatage.json to the proof ZIP."""
    if not is_enabled(NAME, req.entity_id) or not conf("timestamp_on_complete", req.entity_id):
        return {}
    t = timestamp(journal, entity_id=req.entity_id, request_id=req.pk)
    return {"horodatage.tsr": bytes(t.token),
            "horodatage.json": json.dumps(_summary(t), ensure_ascii=False, indent=2).encode()}


# ── Qualified signature ───────────────────────────────────────────────────────────────────────
def send_qualified(actor, req: SignatureRequest) -> QualifiedEnvelope:
    ensure_perm(actor, "documents_sign.add_signaturerequest", entity_id=req.entity_id)
    if req.status != "pending":
        raise ValidationError({"request": "Seule une demande en attente peut partir en signature qualifiée."})
    if req.signers.filter(status="signed").exists():
        raise ValidationError({"request": "Un signataire a déjà signé en signature simple."})
    if QualifiedEnvelope.objects.filter(request_id=req.pk).exists():
        raise ValidationError({"request": "Déjà envoyée au prestataire."})
    signers = [{"name": s.name, "email": s.email, "phone": s.phone} for s in req.signers.all()]
    if any(not s["email"] for s in signers):
        raise ValidationError({"request": "La signature qualifiée demande l'adresse e-mail de chaque signataire."})
    p = QUAL_CONNECTOR.provider(req.entity_id)
    if p.missing():
        raise ValidationError({"request": "Clés manquantes : " + ", ".join(p.missing()) + "."})
    with req.original.open("rb") as f:
        pdf = f.read()
    try:
        with conn.call("qualified_signature", req.entity_id, "envoyer", provider=p.code) as note:
            ref = p.send(None, pdf=pdf, filename=req.original_name, title=req.title, signers=signers,
                         sandbox=conf("sandbox", req.entity_id))
            note["detail"] = f"enveloppe {ref}, {len(signers)} signataire(s)"
    except ProviderError as e:
        raise ValidationError({"request": str(e)}) from None
    with transaction.atomic():
        e = QualifiedEnvelope.objects.create(request_id=req.pk, entity_id=req.entity_id, provider=p.code, ref=ref,
                                             sent_by=actor)
        # The simple circuit stops: its links would let someone sign twice.
        req.status = "cancelled"
        req.message = (req.message + " — envoyée en signature qualifiée")[:500]
        req.save(update_fields=["status", "message"])
        audit.log(actor=actor, action="signature.qualified_sent", obj=req, entity_id=req.entity_id,
                  data={"provider": p.code, "ref": ref})
    return e


def refresh(e: QualifiedEnvelope) -> QualifiedEnvelope:
    if e.status != "sent":
        return e
    p = QUALIFIED[e.provider]
    with conn.call("qualified_signature", e.entity_id, "suivre", provider=p.code) as note:
        status, pdf, msg = p.status(e, sandbox=conf("sandbox", e.entity_id))
        note["detail"] = f"{e.ref} : {status}"
    e.checked_at = timezone.now()
    if status != "sent":
        e.status = status
        e.message = msg[:300]
        if status == "signed" and pdf:
            e.signed_at = timezone.now()
            e.signed_pdf.save(f"signe-qualifie-{e.ref}.pdf", ContentFile(pdf), save=False)
        audit.log(actor=None, action=f"signature.qualified_{status}", obj=e, entity_id=e.entity_id, data={"ref": e.ref})
    e.save()
    return e


def refresh_all() -> int:
    n = 0
    since = timezone.now() - dt.timedelta(days=60)
    for e in QualifiedEnvelope.objects.filter(status="sent", sent_at__gte=since):
        try:
            refresh(e)
            n += 1
        except Exception:
            logger.exception("qualified refresh %s", e.pk)
    return n


def demo_answer(actor, e: QualifiedEnvelope, ok: bool) -> QualifiedEnvelope:
    ensure_perm(actor, "documents_sign.add_signaturerequest", entity_id=e.entity_id)
    if e.provider != "demo" or e.status != "sent":
        raise ValidationError({"envelope": "Seule une enveloppe de démonstration en cours peut être simulée."})
    e.message = "demo:ok" if ok else "demo:ko"
    e.save(update_fields=["message"])
    return refresh(e)


def detail(actor, req_id) -> dict:
    req = sign.get(actor, req_id)
    e = QualifiedEnvelope.objects.filter(request_id=req.pk).first()
    ts = Timestamp.objects.filter(request_id=req.pk).first()
    return {"enabled": is_enabled(NAME, req.entity_id), "can_send": req.status == "pending" and e is None,
            "provider": conf("qualified_provider", req.entity_id),
            "envelope": None if e is None else {
                "id": e.pk, "status": e.status, "status_label": e.get_status_display(), "ref": e.ref,
                "provider": e.provider, "message": "" if e.message.startswith("demo:") else e.message,
                "sent_at": e.sent_at.isoformat(), "signed_at": e.signed_at.isoformat() if e.signed_at else None,
                "has_pdf": bool(e.signed_pdf)},
            "timestamp": None if ts is None else _summary(ts)}


def register() -> None:
    conn.register(TSA_CONNECTOR)
    conn.register(QUAL_CONNECTOR)
    if proof_extra not in sign.PROOF_EXTRAS:
        sign.PROOF_EXTRAS.append(proof_extra)
