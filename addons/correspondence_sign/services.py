"""Replies (outgoing mails) signed electronically before they are sent."""

from __future__ import annotations

from django.core.exceptions import PermissionDenied, ValidationError

from addons.documents_sign.helpers import requests_for, send
from omni.core.activation import is_enabled
from omni.core.permissions import accessible_entities, has_perm
from omni.core.settings import get_setting

NAME = "correspondence_sign"
SOURCE = "correspondence.mail"


def mail(user, pk):
    from modules.correspondence.models import Mail

    m = (
        Mail.objects.select_related("correspondent", "in_reply_to")
        .filter(pk=pk, entity__in=accessible_entities(user))
        .first()
    )
    if m is None or not has_perm(user, "correspondence.view_mail", entity_id=m.entity_id):
        return None
    return m


def body(m) -> str:
    lines = [f"Destinataire : {m.correspondent.name}", f"Objet : {m.subject}"]
    if m.in_reply_to_id:
        lines.append(f"Réponse à votre courrier {m.in_reply_to.their_reference or m.in_reply_to.number}")
    lines += ["", m.summary or ""]
    return "\n".join(lines)


def start(*, actor, mail, signers: list[dict] | None = None):
    if not is_enabled(NAME, mail.entity_id):
        raise PermissionDenied(NAME)
    if not has_perm(actor, "correspondence.change_mail", entity_id=mail.entity_id):
        raise PermissionDenied("correspondence.change_mail")
    if mail.direction != "out":
        raise ValidationError({"__all__": ["Seul un courrier sortant (une réponse) se signe."]})
    if not signers:
        if not actor.email:
            raise ValidationError({"signers": ["Indiquez l'e-mail du signataire : votre compte n'a pas d'adresse."]})
        signers = [{"name": actor.get_full_name() or actor.get_username(), "email": actor.email}]
    return send(
        actor=actor,
        entity_id=mail.entity_id,
        source_type=SOURCE,
        source_id=mail.pk,
        title=f"{mail.number} — {mail.subject}"[:200],
        body=body(mail),
        signers=signers,
        check_perm=False,
    )  # the right to change the mail is the gate


def on_done(req, status: str) -> None:
    if status != "signed" or req.source_type != SOURCE:
        return
    from modules.correspondence.models import Mail

    m = Mail.objects.filter(pk=req.source_id).first()
    if m is None:
        return
    Mail.objects.filter(pk=m.pk).update(has_digital_copy=True)
    if not (get_setting(NAME, "archive_signed", entity=m.entity_id) and is_enabled("archives", m.entity_id)):
        return
    from django.core.files.uploadedfile import SimpleUploadedFile

    from modules.archives.models import Document
    from modules.archives.services.archive import file_document

    previous = Document.objects.filter(source_type=SOURCE, source_id=str(m.pk)).first()
    node_id = previous.node_id if previous else None
    if node_id is None or not req.certificate:
        return  # filed only beside the mail's own archive (its heading is the mail's)
    with req.certificate.open("rb") as f:
        cert = f.read()
    try:
        file_document(
            actor=req.created_by,
            entity_id=m.entity_id,
            node_id=node_id,
            title=f"Certificat de signature — {m.number}",
            upload=SimpleUploadedFile("certificat.pdf", cert, content_type="application/pdf"),
            source=(SOURCE, str(m.pk), m.number),
        )
    except Exception:  # noqa: BLE001 - archiving the certificate is a convenience, never blocking
        return


def status(mail) -> list[dict]:
    return requests_for(SOURCE, mail.pk)
