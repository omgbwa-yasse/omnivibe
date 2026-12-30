"""Documents of a workplace (137) opened in the editors of the office (147). The space decides who reads and who writes;
the office only holds the live copy, sent back to the space as a new version."""
from __future__ import annotations

from django.core.files.base import ContentFile
from django.db import transaction
from django.utils.text import get_valid_filename
from django.utils.translation import gettext as _

from modules.office import kinds
from modules.office import services as office
from modules.office.models import Document as Page
from modules.workplaces import services as spaces
from modules.workplaces.models import RANK, Document, NodePermission
from omni.core.activation import is_enabled
from omni.vertical import require

ADDON = PREFIX = "office_workplaces"


def of(d: Page) -> Document | None:
    return Document.objects.select_related("workplace", "folder").filter(pk=d.source.split(":", 1)[1]).first()


def level(d: Page, user) -> str:
    """RG01: the right of the space. Reading for its readers, writing from « contributor », nothing outside."""
    doc = of(d)
    if doc is None or doc.archived_at or not is_enabled(ADDON, d.entity_id):
        return ""
    role = spaces.rank(doc.workplace, user)
    seen = spaces.visible_nodes(Document.objects.filter(pk=doc.pk), user, Document).exists()
    if not (role and seen):
        return ""
    busy = doc.locked_by_id and doc.locked_by_id != user.pk
    if role < RANK["contributor"] or doc.workplace.status != "active" or not doc.is_current or busy:
        return "view"
    if doc.restricted and role < RANK["admin"] and not _may_edit(doc, user):
        return "view"
    return "edit"


def _may_edit(doc: Document, user) -> bool:
    member = spaces.member_of(doc.workplace, user)
    rows = NodePermission.objects.filter(document=doc, can_edit=True)
    return rows.filter(member=member).exists() or rows.filter(group__links__member=member).exists()


@transaction.atomic
def edit_online(doc: Document, actor, data=None) -> dict:
    """RG02: one live copy per document, made the first time from the file of the space."""
    Document.objects.select_for_update().get(pk=doc.pk)
    require(is_enabled(ADDON, doc.entity_id), "RG02", _("This application is not enabled."))
    require(doc.is_current and not doc.archived_at, "RG02", _("Only the current version is edited."))
    page = Page.objects.filter(source=f"{PREFIX}:{doc.pk}").first()
    if page is None:
        ext = office.extension(doc.file.name)
        require(kinds.for_extension(ext, doc.entity_id) is not None, "RG02",
                _("No installed editor opens this type of file."))
        with doc.file.open("rb") as f:
            page = office.receive(actor=actor, entity_id=doc.entity_id,
                                  file=ContentFile(f.read(), name=doc.file.name.rsplit("/", 1)[-1]))
        require(page.kind != "file", "RG02",
                _("This file is damaged or protected: it stays available for download."))
        page.name, page.source = doc.name.removesuffix(f".{ext}")[:190], f"{PREFIX}:{doc.pk}"
        page.save(update_fields=["name", "source"])
    if not level(page, actor):
        raise spaces.PermissionDenied("workplaces.view_document")
    return {"open": f"/office/{page.pk}"}


@transaction.atomic
def publish(d: Page, actor) -> Page:
    """RG03: the live copy becomes the next version of the document of the space (its quota, its lock, its journal)."""
    doc = of(d)
    require(doc is not None and doc.is_current, "RG03", _("The document of the space has another version since."))
    ext = office.extension(d.filename)
    kind = kinds.enabled(d.entity_id)[d.kind]
    if kind.exporter(ext) is None:
        ext = next(f.ext for f in kind.formats if f.dump)
    data, mime = office.export(d, ext)
    file = ContentFile(data, name=f"{get_valid_filename(d.name)}.{ext}")
    file.content_type = mime
    new = Document(entity_id=doc.entity_id, workplace=doc.workplace, folder=doc.folder, name=doc.name,
                   description=doc.description, file=file, created_by=actor, updated_by=actor)
    spaces.document_rules(new, True)
    new.save()
    for grant in NodePermission.objects.filter(document=doc):    # who could read the last version reads this one
        grant.pk, grant.document = None, new
        grant.save()
    spaces.on_document_saved(new, True)
    d.source = f"{PREFIX}:{new.pk}"
    d.save(update_fields=["source"])
    return d


def origin(d: Page) -> dict:
    doc = of(d)
    return {"label": str(doc.workplace), "href": f"/apps/workplaces/documents/{doc.pk}"} if doc else {}
