"""Shared by the « → Signature » add-ons: a letter-style PDF of a record, sent for signature, and the requests
already made for that record."""

from __future__ import annotations

from .models import SignatureRequest
from .services import create


def record_pdf(entity_id: int, title: str, body: str) -> bytes:
    from modules.documents.services import render_pdf

    return render_pdf(entity_id=entity_id, body=body, title=title)


def send(
    *,
    actor,
    entity_id: int,
    source_type: str,
    source_id,
    title: str,
    body: str,
    signers: list[dict],
    message: str = "",
    pdf: bytes | None = None,
    check_perm: bool = True,
) -> SignatureRequest:
    data = pdf or record_pdf(entity_id, title, body)
    return create(
        actor=actor,
        entity_id=entity_id,
        title=title,
        pdf=data,
        filename=f"{title[:80]}.pdf",
        signers=signers,
        message=message,
        source_type=source_type,
        source_id=str(source_id),
        check_perm=check_perm,
    )


def requests_for(source_type: str, source_id) -> list[dict]:
    rows = SignatureRequest.objects.filter(source_type=source_type, source_id=str(source_id)).prefetch_related(
        "signers"
    )
    return [
        {
            "id": str(r.pk),
            "title": r.title,
            "status": r.status,
            "status_label": r.get_status_display(),
            "created_at": r.created_at.isoformat(),
            "link": f"/documents/signatures/{r.pk}",
            "signers": [{"name": s.name, "status": s.status} for s in r.signers.all()],
        }
        for r in rows
    ]
