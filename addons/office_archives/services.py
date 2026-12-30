"""Add-on « Archivage des documents du Bureau » (147 → 14).

RG01 Filing needs the right to modify the document, and the right to file in module 14, configured.
RG02 The archived file is made from the saved content: PDF/A, TIFF, or the file as it is. The editable file may be
     kept as the version before.
RG03 One record per document: filed again after a change, it receives a new version; without a change it is refused.
     Once the record is closed, destroyed or removed, the next filing opens a new one."""
from __future__ import annotations

import hashlib
import json
import re

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.utils import timezone
from django.utils.text import get_valid_filename
from django.utils.translation import gettext as _

from modules.archives import permissions as AP
from modules.archives import selectors as archives_of
from modules.archives.models import Document as Record
from modules.archives.models import FilingNode
from modules.archives.services import archive as archives
from modules.office import convert
from modules.office import services as office
from modules.office.models import Document, Folder
from omni.core.activation import is_enabled
from omni.core.permissions import PermissionDenied, has_perm
from omni.core.settings import get_setting
from omni.vertical import require

from .models import ArchivedCopy

ADDON = "office_archives"
SOURCE = "office.document"
F = ArchivedCopy.Format
TIFF, PDF = "image/tiff", "application/pdf"
CODE = re.compile(r"\[\w+\] ")


def setting(key: str, entity_id: int):
    return get_setting("office", key, entity=entity_id)


def offered(user, entity_id: int) -> bool:
    return is_enabled(ADDON, entity_id) and has_perm(user, AP.ADD, entity_id=entity_id)


def cards(ids: list[int], user) -> dict[int, dict]:
    """What the lists show of the filed documents; the link only for who may open the record."""
    out = {}
    rows = ArchivedCopy.objects.filter(document_id__in=ids)
    visible = {str(pk) for pk in archives_of.visible_documents(user).filter(
        pk__in=[c.record_id for c in rows]).values_list("pk", flat=True)}
    for c in rows:
        out[c.document_id] = {"at": c.filed_at, "format": c.format,
                              "href": f"/archives/{c.record_id}" if c.record_id in visible else ""}
    return out


def options(user, entity_id: int) -> dict:
    """Headings of the filing plan in the order of the plan, formats and default choices."""
    if not offered(user, entity_id):
        raise PermissionDenied(AP.ADD)
    below: dict[int | None, list[FilingNode]] = {}
    for n in FilingNode.objects.filter(entity_id=entity_id, is_active=True).order_by("code"):
        below.setdefault(n.parent_id, []).append(n)
    out: list[dict] = []

    def walk(parent, depth: int) -> None:
        for n in below.get(parent, []):
            out.append({"id": n.pk, "code": n.code, "title": n.title, "depth": depth})
            walk(n.pk, depth + 1)
    walk(None, 0)
    last = Record.objects.filter(entity_id=entity_id, created_by=user, source_type=SOURCE).order_by("-created_at")
    return {"ready": archives_of.is_configured(entity_id), "nodes": out, "format": setting("archive_format", entity_id),
            "keep_source": setting("archive_keep_source", entity_id),
            "node_id": last.values_list("node_id", flat=True).first()}


def inside(folder: Folder, user) -> list[Document]:
    """Documents of a folder and of its sub-folders that the person may file."""
    ids, wave = [folder.pk], [folder.pk]
    while wave:
        wave = list(Folder.objects.filter(parent_id__in=wave).values_list("pk", flat=True))
        ids += wave
    rows = office.visible_documents(user).filter(folder_id__in=ids, trashed_at__isnull=True)
    return list(rows.order_by("name", "pk"))


def stamp(d: Document) -> str:
    raw = d.sha256 if d.kind == "file" else json.dumps(d.content, sort_keys=True)
    return hashlib.sha256(f"{d.kind}|{raw}".encode()).hexdigest()


def _name(d: Document, ext: str) -> str:
    base = d.name.rsplit(".", 1)[0] if d.kind == "file" and "." in d.name else d.name
    try:
        base = get_valid_filename(base)[:180]
    except Exception:                                    # noqa: BLE001 — a name made of signs only
        base = "document"
    return f"{base}.{ext}"


def _source_file(d: Document) -> SimpleUploadedFile:
    """The document as it can be opened again: its own file, or the first export of its editor."""
    if d.kind == "file":
        return SimpleUploadedFile(d.filename, office.original(d), content_type=d.mime)
    fmt = next(f for f in office.editor(d).formats if f.dump and f.ext != "pdf")
    data, mime = office.export(d, fmt.ext)
    return SimpleUploadedFile(_name(d, fmt.ext), data, content_type=mime)


def _files(d: Document, wanted: str, keep_source: bool) -> tuple[list[SimpleUploadedFile], set[str]]:
    """RG02: the files to add, the last one being the version shown."""
    if wanted == F.ORIGINAL:
        return [_source_file(d)], set()
    data, lost = convert.to_pdfa(d)
    if wanted == F.TIFF:
        data = convert.to_tiff(data, setting("archive_tiff_dpi", d.entity_id),
                               setting("archive_tiff_color", d.entity_id))
        made = SimpleUploadedFile(_name(d, "tif"), data, content_type=TIFF)
    else:
        made = SimpleUploadedFile(_name(d, "pdf"), data, content_type=PDF)
    return [*([_source_file(d)] if keep_source else []), made], lost


@transaction.atomic
def file(d: Document, actor, *, node_id: int, fmt: str = F.PDFA, keep_source: bool = False,
         confidential: bool = False) -> tuple[ArchivedCopy, set[str]]:
    office.need(d, actor, "edit")                                                                     # RG01
    if not offered(actor, d.entity_id):
        raise PermissionDenied(AP.ADD)
    require(archives_of.is_configured(d.entity_id), "RG01", _("Module 14 Archives is not configured yet."))
    require(d.trashed_at is None, "RG01", _("This document is in the trash."))
    require(fmt in F.values, "RG02", _("Choose a format."), "format")
    Document.objects.select_for_update().get(pk=d.pk)
    copy = ArchivedCopy.objects.filter(document=d).first()
    record = Record.objects.filter(pk=copy.record_id, status=Record.Status.ACTIVE).first() if copy else None
    mark = stamp(d)
    require(not (record and copy.stamp == mark and copy.format == fmt), "RG03",
            _("This document is already filed and has not changed since."))
    files, lost = _files(d, fmt, keep_source)
    if record is None:
        record = archives.file_document(
            actor=actor, entity_id=d.entity_id, node_id=node_id, title=d.name, upload=files.pop(0),
            document_date=timezone.localdate(d.edited_at or d.created_at), confidential=confidential,
            source=(SOURCE, str(d.pk), d.name[:120]))
    for f in files:
        archives.add_version(document=record, actor=actor, upload=f)
    copy, _new = ArchivedCopy.objects.update_or_create(document=d, defaults={
        "entity_id": d.entity_id, "record_id": str(record.pk), "format": fmt, "stamp": mark,
        "filed_at": timezone.now(), "filed_by": actor, "updated_by": actor}, create_defaults={
        "entity_id": d.entity_id, "record_id": str(record.pk), "format": fmt, "stamp": mark,
        "filed_at": timezone.now(), "filed_by": actor, "created_by": actor, "updated_by": actor})
    return copy, lost


def file_many(docs: list[Document], actor, **choices) -> list[dict]:
    """Each document on its own: one refusal does not stop the others."""
    out = []
    for d in docs:
        row = {"id": d.pk, "name": d.name, "ok": True, "message": "", "href": "", "lost": ""}
        try:
            copy, lost = file(d, actor, **choices)
            row |= {"href": f"/archives/{copy.record_id}", "lost": " ".join(sorted(lost)[:20])}
        except ValidationError as e:
            row |= {"ok": False, "message": CODE.sub("", " ".join(e.messages))}
        except PermissionDenied:
            row |= {"ok": False, "message": _("You do not have the right to file this document.")}
        out.append(row)
    return out
