"""Filing of generated files in Archivage (module 14), in the heading each person chose."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile

from omni.core.activation import is_enabled

from .models import ArchiveFolder, GeneratedFile


def headings(entity_id: int) -> list[dict]:
    if not is_enabled("archives", entity_id):
        return []
    from modules.archives.models import FilingNode

    return [
        {"id": n.pk, "label": f"{n.code} {n.title}"}
        for n in FilingNode.objects.filter(entity_id=entity_id, is_active=True).order_by("code")
    ]


def set_folder(*, user, entity_id: int, node_id: int | None) -> ArchiveFolder | None:
    if not node_id:
        ArchiveFolder.objects.filter(user=user, entity_id=entity_id).delete()
        return None
    if node_id not in {h["id"] for h in headings(entity_id)}:
        raise ValidationError({"node_id": ["Choisissez une rubrique active du plan de classement."]})
    folder, _ = ArchiveFolder.objects.update_or_create(user=user, entity_id=entity_id, defaults={"node_id": node_id})
    return folder


def file(f: GeneratedFile) -> str:
    """File it in the person's heading; returns an error text ("" when filed or when no heading is chosen)."""
    folder = ArchiveFolder.objects.filter(user=f.user, entity_id=f.entity_id).first()
    if folder is None or not is_enabled("archives", f.entity_id):
        return ""
    from modules.archives.services.archive import file_document

    try:
        doc = file_document(
            actor=f.user,
            entity_id=f.entity_id,
            node_id=folder.node_id,
            title=f.name,
            upload=SimpleUploadedFile(f.name, bytes(f.data), content_type=f.mime),
            source=("ai_skills.file", str(f.pk), "Assistant IA"),
        )
    except (ValidationError, PermissionError) as exc:  # not configured, no right, heading closed…
        return " ".join(sum(getattr(exc, "message_dict", {"": [str(exc)]}).values(), []))[:300]
    except Exception as exc:  # noqa: BLE001 - archiving must never lose the generated file
        return str(exc)[:300]
    f.document_id = str(doc.pk)
    f.save(update_fields=["document_id"])
    return ""
