"""RG01 the current version of each document is indexed when it is filed or versioned (after commit) and when the
re-index command runs; RG02 nothing is kept for a destroyed document; RG03 search respects the archives rights
(visible documents, confidential ones only for allowed readers); RG04 files above P01 MB are not read."""

from __future__ import annotations

import logging
import re

from django.db.models import Q

from modules.archives.models import Document
from modules.archives.selectors import can_see_confidential, visible_documents
from modules.archives.storage import for_version
from omni.core.activation import is_enabled
from omni.core.settings import get_setting
from omni.search import Hit

from . import extract as ex
from .models import DocumentText

NAME = "archives_fulltext"
log = logging.getLogger("omni.archives_fulltext")
MAX_CHARS = 2_000_000


def index(document: Document) -> DocumentText | None:
    v = document.versions.order_by("-number").first()
    if v is None or not v.available:
        DocumentText.objects.filter(document=document).delete()
        return None
    done = DocumentText.objects.filter(document=document, sha256=v.sha256).first()
    if done:
        return done
    limit = int(get_setting(NAME, "max_mb", entity=document.entity_id) or 20) * 1024 * 1024
    text, state = "", DocumentText.State.OK
    if v.size > limit:
        state = DocumentText.State.UNSUPPORTED
    else:
        try:
            data = b"".join(for_version(v).open(v.storage_ref))
            text = ex.extract(data, v.mime_type)[:MAX_CHARS]
            state = DocumentText.State.OK if text.strip() else DocumentText.State.EMPTY
        except ex.Unsupported:
            state = DocumentText.State.UNSUPPORTED
        except Exception:  # a bad file must never break the archives
            log.exception("extraction failed for document %s", document.pk)
            state = DocumentText.State.ERROR
    row, _c = DocumentText.objects.update_or_create(
        document=document,
        defaults={
            "entity_id": document.entity_id,
            "version": v.number,
            "sha256": v.sha256,
            "state": state,
            "text": text,
            "chars": len(text),
        },
    )
    return row


def on_version(event: str, payload: dict) -> None:
    if not is_enabled(NAME, payload.get("entity_id")):
        return
    doc = Document.objects.filter(pk=payload.get("document_id")).first()
    if doc is not None:
        index(doc)


def on_destroyed(event: str, payload: dict) -> None:
    DocumentText.objects.filter(document_id=payload.get("document_id")).delete()


def snippet(text: str, query: str, width: int = 80) -> str:
    words = [w for w in query.split() if len(w) > 1]
    m = re.search("|".join(re.escape(w) for w in words), text, re.I) if words else None
    if not m:
        return text[: width * 2].replace("\n", " ")
    a, b = max(m.start() - width, 0), min(m.end() + width, len(text))
    return ("…" if a else "") + text[a:b].replace("\n", " ") + ("…" if b < len(text) else "")


def search(user, query: str, *, limit: int = 20, entity_id: int | None = None) -> list[dict]:
    words = [w for w in query.split() if len(w) > 1]
    if not words:
        return []
    cond = Q()
    for w in words:
        cond &= Q(fulltext__text__icontains=w)
    qs = visible_documents(user).filter(cond, fulltext__state=DocumentText.State.OK)
    if entity_id:
        qs = qs.filter(entity_id=entity_id)
    out = []
    for d in qs.select_related("node", "fulltext").order_by("-created_at")[: limit * 3]:
        if not can_see_confidential(user, d):
            continue
        out.append(
            {
                "id": str(d.pk),
                "title": d.title,
                "node": f"{d.node.code} {d.node.title}",
                "version": d.fulltext.version,
                "snippet": snippet(d.fulltext.text, query),
            }
        )
        if len(out) >= limit:
            break
    return out


def provider(*, user, query: str, limit: int) -> list[Hit]:
    return [
        Hit("archives_fulltext", "document", r["id"], r["title"], r["snippet"][:140], f"/archives/{r['id']}")
        for r in search(user, query, limit=limit)
    ]


def stats(entity_id: int) -> dict:
    qs = DocumentText.objects.filter(entity_id=entity_id)
    by = {k: qs.filter(state=k).count() for k in DocumentText.State.values}
    total = Document.objects.filter(entity_id=entity_id).count()
    return {
        "documents": total,
        "indexed": sum(by.values()),
        "by_state": by,
        "missing": max(total - sum(by.values()), 0),
    }


def reindex(entity_id: int | None = None, *, force: bool = False) -> int:
    qs = Document.objects.all() if entity_id is None else Document.objects.filter(entity_id=entity_id)
    n = 0
    for d in qs.iterator():
        if not is_enabled(NAME, d.entity_id):
            continue
        if force:
            DocumentText.objects.filter(document=d).delete()
        if index(d):
            n += 1
    return n
