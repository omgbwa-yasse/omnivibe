"""Add-on « Versement des documents d'espace » (137 → 14): the current version of a workspace document is filed in
a heading of the filing plan, with its file and checksum; a document is filed once (the record keeps its source).

Rules: AR1 module 14 configured; AR2 an administrator of the space (or `workplaces.view_all`) and the right to
file in 14; AR3 only current, untrashed versions; AR4 the checksum of the filed copy equals the workspace one."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.utils.translation import gettext as _

from modules.workplaces import services as wp
from modules.workplaces.models import Document, Workplace
from omni.core.permissions import PermissionDenied, has_perm
from omni.core.settings import get_setting

from .models import FiledDocument

M = "workplaces"


def _need_admin(space: Workplace, actor) -> None:
    if wp.rank(space, actor) < wp.RANK["admin"] and not has_perm(actor, f"{M}.view_all", entity_id=space.entity_id):
        raise PermissionDenied(f"{M}.role_admin")


def candidates(space: Workplace):
    """AR3: current, untrashed documents of the space not filed yet."""
    done = FiledDocument.objects.filter(entity_id=space.entity_id).values("workplace_document_id")
    return Document.objects.filter(workplace=space, is_current=True, archived_at__isnull=True).exclude(pk__in=done)


@transaction.atomic
def file(*, document: Document, node_id: int, actor) -> FiledDocument:
    from modules.archives.selectors import is_configured
    from modules.archives.services import archive as archives
    if not is_configured(document.entity_id):
        raise ValidationError({"__all__": [_("Module 14 Archives is not configured yet.")]})          # AR1
    _need_admin(document.workplace, actor)                                                              # AR2
    if not document.is_current or document.archived_at is not None:
        raise ValidationError({"document_id": [_("Only the current version of a document is filed.")]})  # AR3
    if FiledDocument.objects.filter(workplace_document=document).exists():
        raise ValidationError({"document_id": [_("This document is already filed.")]})
    with document.file.open("rb") as fh:
        data = fh.read()
    upload = SimpleUploadedFile(document.file.name.rsplit("/", 1)[-1], data,
                                content_type=document.mime_type or "application/octet-stream")
    record = archives.file_document(actor=actor, entity_id=document.entity_id, node_id=node_id,
                                    title=document.name, upload=upload,
                                    document_date=document.created_at.date() if document.created_at else None,
                                    source=("workplaces.document", str(document.pk),
                                            f"{document.workplace.number or document.workplace.name} — "
                                            f"{document.name} v{document.version}"[:120]))
    version = record.versions.order_by("-pk").first()
    if version is not None and document.sha256 and version.sha256 != document.sha256:                 # AR4
        raise ValidationError({"__all__": [_("The filed copy does not match the original (checksum).")]})
    link = FiledDocument.objects.create(entity_id=document.entity_id, workplace_document=document,
                                        record_id=str(record.pk), sha256=document.sha256, filed_by=actor)
    wp.log(document.workplace, actor, "document_filed", document, f"{document.name} → 14 ({record.pk})")
    return link


def file_many(*, space: Workplace, document_ids: list, node_id: int, actor) -> list[FiledDocument]:
    _need_admin(space, actor)
    docs = Document.objects.filter(workplace=space, pk__in=document_ids)
    return [file(document=d, node_id=node_id, actor=actor) for d in docs]


def on_workplace_archived(event: str, payload: dict) -> None:
    """When a space is archived, file its documents in the heading P40 if one is set (otherwise nothing)."""
    node_id = get_setting("workplaces", "archives.auto_node", entity=payload.get("entity_id"))
    if not node_id:
        return
    space = Workplace.objects.filter(pk=payload.get("id")).first()
    if space is None or space.owner is None:
        return
    for d in candidates(space):
        try:
            file(document=d, node_id=int(node_id), actor=space.owner)
        except (ValidationError, PermissionDenied):
            continue
