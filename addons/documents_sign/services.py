"""Electronic signature: frozen PDF, links to the signers, one-time code, chained evidence, certificate, proof."""

from __future__ import annotations

import base64
import datetime as dt
import hashlib
import io
import json
import logging
import os
import re
import secrets
import zipfile

from django.apps import apps
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from modules.documents.pdf import A4, PdfDocument
from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.models import Entity
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from .models import SignatureRequest, Signer

NAME = "documents_sign"
MAX_PDF = 20 * 1024 * 1024
MAX_SIGNERS = 10
MAX_PNG = 300 * 1024
CODE_MINUTES = 10
logger = logging.getLogger("omni.documents_sign")

# Other add-ons add files to the proof: fn(req, journal_bytes) -> {filename: bytes} (e.g. an RFC 3161 timestamp).
PROOF_EXTRAS: list = []


# Add-ons told when a request they created ends: {source_type prefix: fn(request, status)}, status signed|declined.
ON_DONE: dict = {}


def register_source(prefix: str, fn) -> None:
    ON_DONE[prefix] = fn


def _tell(req: SignatureRequest) -> None:
    fn = next((f for p, f in ON_DONE.items() if req.source_type.startswith(p)), None)
    if fn is not None:
        transaction.on_commit(lambda: fn(req, req.status))


def conf(key: str, entity_id: int):
    return get_setting(NAME, key, entity=entity_id)


def sha(data: bytes | str) -> str:
    return hashlib.sha256(data.encode() if isinstance(data, str) else data).hexdigest()


def web_url(signer: Signer) -> str:
    return f"{os.environ.get('OMNI_PUBLIC_WEB_URL', 'http://localhost:3000').rstrip('/')}/signer/{signer.token}"


def _send(entity_id: int, signer: Signer, subject: str, text: str) -> None:
    """Email when there is an address, SMS otherwise (add-on notifications_sms_whatsapp)."""
    if signer.email:
        send_mail(subject=subject, message=text, from_email=None, recipient_list=[signer.email], fail_silently=True)
    elif (
        signer.phone
        and is_enabled("notifications_sms_whatsapp", entity_id)
        and apps.is_installed("addons.notifications_sms_whatsapp")
    ):
        from addons.notifications_sms_whatsapp import services as sms

        try:
            sms.send(entity_id=entity_id, phone=signer.phone, body=text, source="documents_sign")
        except ValidationError:
            logger.warning("signer %s: invalid number", signer.pk)


def _invite(req: SignatureRequest, signer: Signer) -> None:
    entity = req.entity.name
    text = (
        f"{entity} vous invite à signer « {req.title} ».\n{req.message}\n\nOuvrir le document : "
        f"{web_url(signer)}\nÀ signer avant le {timezone.localtime(req.expires_at):%d/%m/%Y}."
    )
    _send(req.entity_id, signer, f"Document à signer — {req.title}", text)


def _clean_signers(signers: list[dict]) -> list[dict]:
    out = []
    for i, s in enumerate(signers or [], 1):
        name = str(s.get("name", "")).strip()
        email = str(s.get("email", "")).strip().lower()
        phone = str(s.get("phone", "")).strip()
        if not name and not email and not phone:
            continue
        if not name or not (email or phone):
            raise ValidationError({"signers": [f"Signataire {i} : nom et courriel (ou téléphone) obligatoires."]})
        if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValidationError({"signers": [f"Signataire {i} : adresse électronique invalide."]})
        out.append({"name": name[:200], "email": email, "phone": phone[:40], "order": i})
    if not out:
        raise ValidationError({"signers": ["Ajoutez au moins un signataire."]})
    if len(out) > MAX_SIGNERS:
        raise ValidationError({"signers": [f"Au plus {MAX_SIGNERS} signataires."]})
    return out


@transaction.atomic
def create(
    *,
    actor,
    entity_id: int,
    title: str,
    pdf: bytes,
    filename: str,
    signers: list[dict],
    message: str = "",
    source_type: str = "",
    source_id: str = "",
    check_perm: bool = True,
) -> SignatureRequest:
    if check_perm:  # False only for a request an add-on opens by itself (a workflow step)
        ensure_perm(actor, "documents_sign.add_signaturerequest", entity_id=entity_id)
    title = (title or "").strip()
    if not title:
        raise ValidationError({"title": ["Donnez un titre au document."]})
    if not pdf.startswith(b"%PDF-"):
        raise ValidationError({"file": ["Seul un fichier PDF peut être signé."]})
    if len(pdf) > MAX_PDF:
        raise ValidationError({"file": ["Le PDF dépasse 20 Mo."]})
    people = _clean_signers(signers)
    days = int(conf("validity_days", entity_id))
    name = re.sub(r"[^\w.-]+", "_", filename or "document.pdf")[:150] or "document.pdf"
    req = SignatureRequest(
        entity_id=entity_id,
        title=title[:200],
        message=(message or "")[:500],
        original_name=name,
        original_sha256=sha(pdf),
        source_type=source_type[:80],
        source_id=str(source_id)[:64],
        created_by=actor,
        expires_at=timezone.now() + dt.timedelta(days=days),
    )
    req.original.save(name if name.lower().endswith(".pdf") else f"{name}.pdf", ContentFile(pdf), save=False)
    req.save()
    for p in people:
        Signer.objects.create(request=req, **p)
    audit.log(
        actor=actor, action="signature.request", obj=req, data={"sha256": req.original_sha256, "signers": len(people)}
    )
    transaction.on_commit(lambda: [_invite(req, s) for s in req.signers.all()])
    return req


def create_from_template(
    *,
    actor,
    entity_id: int,
    code: str,
    context: dict,
    signers: list[dict],
    title: str = "",
    message: str = "",
    source_type: str = "",
    source_id: str = "",
) -> SignatureRequest:
    """Used by the other modules: the PDF comes from the document engine (module 121)."""
    from modules.documents.services import render_pdf

    pdf = render_pdf(entity_id=entity_id, code=code, context=context, title=title)
    return create(
        actor=actor,
        entity_id=entity_id,
        title=title or code,
        pdf=pdf,
        filename=f"{code}.pdf",
        signers=signers,
        message=message,
        source_type=source_type,
        source_id=source_id,
    )


def visible(actor, entity_id: int):
    ensure_perm(actor, "documents_sign.view_signaturerequest", entity_id=entity_id)
    return SignatureRequest.objects.filter(entity_id=entity_id).prefetch_related("signers")


def get(actor, pk) -> SignatureRequest:
    req = SignatureRequest.objects.filter(pk=pk).prefetch_related("signers").first()
    if req is None:
        raise ValidationError({"request": ["Introuvable."]})
    ensure_perm(actor, "documents_sign.view_signaturerequest", entity_id=req.entity_id)
    return req


def cancel(actor, req: SignatureRequest) -> SignatureRequest:
    ensure_perm(actor, "documents_sign.cancel_signaturerequest", entity_id=req.entity_id)
    if req.status != "pending":
        raise ValidationError({"status": ["Seule une demande en attente peut être annulée."]})
    req.status = "cancelled"
    req.save(update_fields=["status"])
    audit.log(actor=actor, action="signature.cancel", obj=req)
    return req


def remind(actor, req: SignatureRequest) -> int:
    ensure_perm(actor, "documents_sign.cancel_signaturerequest", entity_id=req.entity_id)
    if req.status != "pending":
        raise ValidationError({"status": ["La demande n'attend plus de signature."]})
    waiting = list(req.signers.filter(status="pending"))
    for s in waiting:
        _invite(req, s)
    return len(waiting)


def expire_old() -> int:
    return SignatureRequest.objects.filter(status="pending", expires_at__lt=timezone.now()).update(status="expired")


# ── Signer (public page) ────────────────────────────────────────────────────────────────────────


def by_token(token) -> Signer:
    s = Signer.objects.select_related("request", "request__entity").filter(token=token).first()
    if s is None:
        raise ValidationError({"token": ["Lien de signature inconnu."]})
    req = s.request
    if req.status == "pending" and req.expires_at < timezone.now():
        req.status = "expired"
        req.save(update_fields=["status"])
    if s.viewed_at is None:
        s.viewed_at = timezone.now()
        s.save(update_fields=["viewed_at"])
    return s


def _open(s: Signer) -> None:
    if s.request.status != "pending":
        raise ValidationError({"status": [f"Ce document n'est plus à signer ({s.request.get_status_display()})."]})
    if s.status != "pending":
        raise ValidationError({"status": ["Vous avez déjà répondu."]})


def code_needed(s: Signer) -> bool:
    return bool(conf("require_code", s.request.entity_id)) and bool(s.email or s.phone)


def send_code(s: Signer) -> None:
    _open(s)
    if s.code_expires_at and s.code_expires_at - dt.timedelta(minutes=CODE_MINUTES - 1) > timezone.now():
        raise ValidationError({"code": ["Un code vient d'être envoyé : patientez une minute."]})
    code = f"{secrets.randbelow(10**6):06d}"
    s.code_hash, s.code_attempts = sha(f"{s.token}:{code}"), 0
    s.code_expires_at = timezone.now() + dt.timedelta(minutes=CODE_MINUTES)
    s.save(update_fields=["code_hash", "code_attempts", "code_expires_at"])
    _send(
        s.request.entity_id,
        s,
        "Votre code de signature",
        f"Votre code pour signer « {s.request.title} » : {code}. Ne le communiquez à personne.",
    )


def _check_code(s: Signer, code: str) -> None:
    if not code_needed(s):
        return
    wrong = ValidationError({"code": ["Code incorrect ou expiré."]})
    if not s.code_hash or not s.code_expires_at or s.code_expires_at < timezone.now() or s.code_attempts >= 5:
        raise wrong
    if not secrets.compare_digest(s.code_hash, sha(f"{s.token}:{re.sub(r'[^0-9]', '', code or '')}")):
        Signer.objects.filter(pk=s.pk).update(code_attempts=s.code_attempts + 1)
        raise wrong


def _png(data_url: str) -> bytes:
    m = re.fullmatch(r"data:image/png;base64,([A-Za-z0-9+/=]+)", data_url or "")
    raw = base64.b64decode(m.group(1)) if m else b""
    if not raw.startswith(b"\x89PNG") or len(raw) > MAX_PNG or len(raw) < 200:
        raise ValidationError({"signature": ["Tracez votre signature dans le cadre."]})
    return raw


@transaction.atomic
def sign(s: Signer, *, code: str, typed_name: str, signature: str, consent: bool, ip: str, user_agent: str) -> Signer:
    s = Signer.objects.select_for_update().select_related("request", "request__entity").get(pk=s.pk)
    _open(s)
    if not consent:
        raise ValidationError({"consent": ["Cochez « J'ai lu le document et je le signe »."]})
    typed = " ".join((typed_name or "").split())
    if len(typed) < 2:
        raise ValidationError({"typed_name": ["Écrivez votre nom complet."]})
    png = _png(signature)
    _check_code(s, code)
    req = s.request
    previous = (
        req.signers.filter(status="signed")
        .exclude(pk=s.pk)
        .order_by("-signed_at")
        .values_list("evidence_sha256", flat=True)
        .first()
    ) or req.original_sha256
    s.status, s.signed_at, s.typed_name, s.signature_png = "signed", timezone.now(), typed[:200], signature
    s.ip, s.user_agent, s.code_hash = ip[:45], (user_agent or "")[:300], ""
    s.evidence_sha256 = sha(
        json.dumps(
            {
                "previous": previous,
                "document": req.original_sha256,
                "signer": s.pk,
                "name": s.name,
                "typed": s.typed_name,
                "email": s.email,
                "phone": s.phone,
                "at": s.signed_at.isoformat(),
                "ip": s.ip,
                "signature": sha(png),
            },
            sort_keys=True,
        )
    )
    s.save()
    audit.log(
        actor=None,
        action="signature.sign",
        obj=req,
        entity_id=req.entity_id,
        data={"signer": s.name, "ip": s.ip, "evidence": s.evidence_sha256},
    )
    if not req.signers.exclude(status="signed").exists():
        _complete(req)
        _tell(req)
    return s


@transaction.atomic
def decline(s: Signer, *, reason: str, ip: str) -> Signer:
    _open(s)
    s.status, s.declined_reason, s.ip, s.signed_at = "declined", (reason or "")[:500], ip[:45], timezone.now()
    s.save(update_fields=["status", "declined_reason", "ip", "signed_at"])
    req = s.request
    req.status = "declined"
    req.save(update_fields=["status"])
    audit.log(actor=None, action="signature.decline", obj=req, entity_id=req.entity_id, data={"signer": s.name})
    _tell(req)
    return s


# ── Proof ───────────────────────────────────────────────────────────────────────────────────────


def certificate_pdf(req: SignatureRequest) -> bytes:
    entity: Entity = req.entity
    pdf = PdfDocument(title=f"Certificat de signature — {req.title}")
    page = pdf.new_page()
    x, y, width = 56, A4[1] - 70, A4[0] - 112
    page.text(x, y, "Certificat de signature électronique", 16, bold=True)
    y -= 26
    page.text(x, y, entity.name, 10)
    y -= 30
    for label, value in (
        ("Document", req.title),
        ("Fichier", req.original_name),
        ("Empreinte SHA-256 du document", req.original_sha256),
        ("Demande créée le", f"{timezone.localtime(req.created_at):%d/%m/%Y %H:%M:%S %Z}"),
        (
            "Signée entièrement le",
            f"{timezone.localtime(req.completed_at):%d/%m/%Y %H:%M:%S %Z}" if req.completed_at else "—",
        ),
        ("Référence", str(req.pk)),
    ):
        page.text(x, y, label, 9, bold=True)
        y = page.paragraph(x + 170, y, value, width - 170, 9) - 8
    y -= 10
    page.text(x, y, "Signataires", 12, bold=True)
    y -= 20
    for s in req.signers.all():
        when = f"{timezone.localtime(s.signed_at):%d/%m/%Y %H:%M:%S %Z}" if s.signed_at else "—"
        contact = s.email or s.phone
        page.text(x, y, f"{s.order}. {s.name} ({contact})", 10, bold=True)
        y -= 14
        line = f"Signé le {when} — nom écrit : « {s.typed_name} » — adresse IP {s.ip}"
        y = page.paragraph(x + 12, y, line, width - 12, 9) - 4
        y = page.paragraph(x + 12, y, f"Preuve chaînée : {s.evidence_sha256}", width - 12, 8) - 12
        if y < 120:
            page = pdf.new_page()
            y = A4[1] - 70
    y -= 6
    page.paragraph(
        x,
        y,
        "Chaque preuve est l'empreinte SHA-256 des éléments de la signature (document, signataire, "
        "heure, adresse IP, tracé) et de la preuve précédente : modifier le document ou l'ordre des "
        "signatures change toutes les empreintes. Le dossier de preuve joint contient le document "
        "d'origine, les tracés des signatures et le journal au format JSON.",
        width,
        8,
    )
    return pdf.render()


def _complete(req: SignatureRequest) -> None:
    req.status, req.completed_at = "signed", timezone.now()
    cert = certificate_pdf(req)
    with req.original.open("rb") as f:
        original = f.read()
    log = {
        "request": str(req.pk),
        "title": req.title,
        "entity": req.entity.name,
        "document_sha256": req.original_sha256,
        "completed_at": req.completed_at.isoformat(),
        "certificate_sha256": sha(cert),
        "signers": [
            {
                "order": s.order,
                "name": s.name,
                "email": s.email,
                "phone": s.phone,
                "typed_name": s.typed_name,
                "signed_at": s.signed_at.isoformat(),
                "ip": s.ip,
                "user_agent": s.user_agent,
                "evidence_sha256": s.evidence_sha256,
            }
            for s in req.signers.all()
        ],
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(req.original_name if req.original_name.lower().endswith(".pdf") else "document.pdf", original)
        z.writestr("certificat-de-signature.pdf", cert)
        journal = json.dumps(log, ensure_ascii=False, indent=2).encode()
        z.writestr("journal.json", journal)
        for fn in PROOF_EXTRAS:
            try:
                for name, data in (fn(req, journal) or {}).items():
                    z.writestr(name, data)
            except Exception:  # a timestamp service down must not block the signature
                logger.exception("proof extra failed for %s", req.pk)
        for s in req.signers.all():
            z.writestr(f"signature-{s.order}.png", _png(s.signature_png))
    base = re.sub(r"[^\w-]+", "_", req.title)[:60] or "document"
    req.certificate.save(f"{base}-certificat.pdf", ContentFile(cert), save=False)
    req.proof.save(f"{base}-preuve.zip", ContentFile(buf.getvalue()), save=False)
    req.save(update_fields=["status", "completed_at", "certificate", "proof"])
    audit.log(
        actor=None, action="signature.complete", obj=req, entity_id=req.entity_id, data={"certificate": sha(cert)}
    )
    creator = req.created_by
    if creator and creator.email:
        transaction.on_commit(
            lambda: send_mail(
                subject=f"Document signé — {req.title}",
                from_email=None,
                recipient_list=[creator.email],
                message=f"Tous les signataires ont signé « {req.title} ».",
                fail_silently=True,
            )
        )
