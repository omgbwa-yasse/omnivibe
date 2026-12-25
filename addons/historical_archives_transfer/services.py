"""Transfers from module 14 (current archives) to module 136 (historical archives).

1. `candidates` lists the records kept permanently (and, P32, the closed "review" records that are due) that
   were never transferred. 2. `propose` builds a transfer slip with one line per record (file name, size and
   the SHA-256 recorded by module 14). 3. When the archivist checks the slip, module 136 calls `fetch`, which
   copies the file (never moves it) and recomputes the checksum. 4. Integration stamps the record as
   transferred; a refused slip releases its records."""

from __future__ import annotations

import hashlib

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.archives.models import Document, DocumentVersion, FilingNode
from modules.archives.selectors import is_configured
from modules.archives.storage import for_version
from modules.historical_archives import services as ha
from modules.historical_archives import storage
from modules.historical_archives.models import DescriptionUnit, TransferLine, TransferSlip
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from .models import TransferredRecord

M = "historical_archives"


def _require_configured(entity_id: int) -> None:
    if not is_configured(entity_id):
        raise ValidationError({"__all__": [_("The current archives (module 14) are not configured yet.")]})


def candidates(entity_id: int):
    """Records of module 14 ready for the historical archives, not yet transferred."""
    done = TransferredRecord.objects.filter(entity_id=entity_id).values_list("document_id", flat=True)
    cond = Q(status=Document.Status.KEPT)
    if get_setting(M, "transfer_records.include_review", entity=entity_id):
        cond |= Q(status=Document.Status.CLOSED, retention_rule__final_action=FilingNode.FinalAction.REVIEW,
                  disposal_due_on__lte=timezone.localdate())
    return (Document.objects.filter(entity_id=entity_id).filter(cond).exclude(pk__in=[str(x) for x in done])
            .select_related("node").order_by("node__code", "document_date"))


def _line_for(slip: TransferSlip, doc: Document) -> TransferLine:
    version = DocumentVersion.objects.filter(document=doc).order_by("-number").first()
    line = ha.add_slip_line(
        slip, title=doc.title[:255], date_end=doc.document_date,
        date_range=str(doc.document_date.year) if doc.document_date else "", source_document=str(doc.pk),
        filename=version.filename if version else "", mime_type=version.mime_type if version else "",
        size=version.size if version else None, expected_sha256=version.sha256 if version else "")
    TransferredRecord.objects.create(entity_id=slip.entity_id, document_id=str(doc.pk), slip=slip, line=line)
    return line


@transaction.atomic
def propose(*, entity_id: int, document_ids: list[str], actor, parent_unit_id: int | None = None,
            service: str = "") -> TransferSlip:
    """F05 build a transfer slip from records of module 14."""
    ensure_perm(actor, f"{M}.add_transferslip", entity_id=entity_id)
    _require_configured(entity_id)
    ready = {str(d.pk): d for d in candidates(entity_id).filter(pk__in=document_ids)}
    missing = [x for x in document_ids if str(x) not in ready]
    if missing or not ready:
        raise ValidationError({"document_ids": [_("Not ready for transfer or already transferred: %(ids)s")
                                                % {"ids": ", ".join(map(str, missing)) or "—"}]})
    parent = DescriptionUnit.objects.get(pk=parent_unit_id, entity_id=entity_id) if parent_unit_id else None
    slip = ha.new_slip(entity_id=entity_id, source=TransferSlip.Source.RECORDS, actor=actor, parent_unit=parent,
                       service=service or get_setting(M, "transfer_records.service_label", entity=entity_id))
    for doc_id in document_ids:
        _line_for(slip, ready[str(doc_id)])
    return slip


def fetch(line: TransferLine) -> tuple[str, str, str, int]:
    """Fetcher registered in module 136: copy the latest version of the record into the historical storage."""
    version = DocumentVersion.objects.select_related("document").filter(
        document_id=line.source_document).order_by("-number").first()
    if version is None or not version.storage_ref:
        raise FileNotFoundError(line.source_document)
    data = b"".join(for_version(version).open(version.storage_ref))
    sha = hashlib.sha256(data).hexdigest()
    provider, ref = storage.save(line.entity_id, f"historical_archives/{line.entity_id}/transfers/{line.slip_id}/"
                                                 f"{line.pk}-{sha[:16]}", data, version.mime_type)
    return provider, ref, sha, len(data)


def on_document_kept(event: str, payload: dict) -> None:
    """P30: each record kept permanently joins today's automatic slip (one per entity and day)."""
    entity_id = payload["entity_id"]
    if not get_setting(M, "transfer_records.auto_propose", entity=entity_id) or not is_configured(entity_id):
        return
    doc = Document.objects.filter(pk=payload["document_id"]).first()
    if doc is None or TransferredRecord.objects.filter(entity_id=entity_id, document_id=str(doc.pk)).exists():
        return
    with transaction.atomic():
        slip = TransferSlip.objects.filter(entity_id=entity_id, source=TransferSlip.Source.RECORDS,
                                           status=TransferSlip.Status.PROPOSED,
                                           proposed_on=timezone.localdate()).first()
        if slip is None:
            slip = ha.new_slip(entity_id=entity_id, source=TransferSlip.Source.RECORDS,
                               service=get_setting(M, "transfer_records.service_label", entity=entity_id),
                               notes=_("Automatic slip: records kept permanently in the current archives."))
        _line_for(slip, doc)


def on_slip_closed(event: str, payload: dict) -> None:
    """Integrated → records stamped as transferred; refused → records become candidates again."""
    qs = TransferredRecord.objects.filter(slip_id=payload["id"])
    if event.endswith("refused"):
        qs.delete()
    else:
        qs.update(integrated_at=timezone.now())
