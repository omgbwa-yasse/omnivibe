"""Full-text search in the files attached to the records of every module (core attachments, omni/collab.py).

RG01 — every attached file is read once, after it is saved (post_save on RecordAttachment, after commit), with
the core text extraction (omni/text_extract.py): PDF, Office, text, HTML — and images and scans when ai_ocr is on.
RG02 — a hit is shown only if the user may view the record the file is attached to (its module's `view` right,
the same filter as the global search), so the index never reveals anything.
RG03 — files above the size limit are not read (P01); what was read is capped (P02).
RG04 — the index follows the file: removed with it, rebuilt by `search_fulltext_reindex`.
"""
from __future__ import annotations

import logging

from django.apps import apps
from django.db import transaction
from django.db.models import Q
from django.db.models.signals import post_save
from django.dispatch import receiver

from omni.core.models import RecordAttachment
from omni.core.permissions import filter_queryset
from omni.core.settings import get_setting

from .models import AttachmentText

log = logging.getLogger(__name__)


def _read(att: RecordAttachment) -> bytes:
    if att.where:
        from omni import storage
        return b"".join(storage.from_ref(att.where, att.entity_id).open(att.storage_ref))
    with att.file.open("rb") as f:
        return f.read()


def index(att: RecordAttachment) -> AttachmentText:
    from omni.text_extract import Unsupported, extract
    row, _ = AttachmentText.objects.get_or_create(
        attachment=att, defaults={"entity_id": att.entity_id, "res_model": att.res_model, "res_id": att.res_id})
    limit = int(get_setting("search_fulltext", "max_mb", entity=att.entity_id) or 25) * 1024 * 1024
    state, text, error = AttachmentText.State.OK, "", ""
    if att.size > limit:
        state, error = AttachmentText.State.UNSUPPORTED, "Fichier trop gros"
    else:
        try:
            text = extract(_read(att), att.mime or "")
        except Unsupported:
            state = AttachmentText.State.UNSUPPORTED
        except Exception as e:  # noqa: BLE001 — a broken file never stops the saving of the attachment
            log.warning("search_fulltext: %s", e)
            state, error = AttachmentText.State.FAILED, str(e)[:300]
    cap = int(get_setting("search_fulltext", "max_chars", entity=att.entity_id) or 500000)
    text = (text or "")[:cap]
    if state == AttachmentText.State.OK and not text.strip():
        state = AttachmentText.State.EMPTY
    row.state, row.text, row.error = state, text, error
    row.save()
    return row


@receiver(post_save, sender=RecordAttachment, dispatch_uid="search_fulltext_index")
def _on_attachment(sender, instance: RecordAttachment, created: bool, **kwargs):
    if created:
        pk = instance.pk
        transaction.on_commit(lambda: _index_pk(pk))


def _index_pk(pk: int) -> None:
    att = RecordAttachment.objects.filter(pk=pk).first()
    if att:
        index(att)


def reindex(entity_id: int | None = None, *, force: bool = False) -> int:
    qs = RecordAttachment.objects.all()
    if entity_id:
        qs = qs.filter(entity_id=entity_id)
    if not force:
        qs = qs.filter(fulltext__isnull=True)
    n = 0
    for att in qs.iterator():
        index(att)
        n += 1
    return n


def snippet(text: str, query: str, width: int = 80) -> str:
    low, words = text.lower(), [w.lower() for w in query.split() if len(w) > 1]
    at = min((low.find(w) for w in words if low.find(w) >= 0), default=0)
    start = max(at - width, 0)
    piece = " ".join(text[start:at + width * 2].split())
    return ("… " if start else "") + piece + (" …" if at + width * 2 < len(text) else "")


def _model(res_model: str):
    try:
        return apps.get_model(res_model)
    except (LookupError, ValueError):
        return None


def _link(model, res_id: str) -> str:
    module = model._meta.app_label.removeprefix("omni_")
    try:
        from omni.vertical import REGISTRY
        for r in REGISTRY.get(module, []):
            if r.model is model:
                return f"/apps/{module}/{r.endpoint.split('/', 1)[1]}/{res_id}"
        from omni.sector import SECTOR, _slug
        for prefix, conf in SECTOR.items():
            if conf["app_label"] == model._meta.app_label:
                return f"/apps/{prefix}/{_slug(model)}/{res_id}"
    except Exception:  # noqa: BLE001
        pass
    return ""


def _prefix(model) -> str:
    try:
        from omni.sector import SECTOR
        for prefix, conf in SECTOR.items():
            if conf["app_label"] == model._meta.app_label:
                return prefix
    except Exception:  # noqa: BLE001
        pass
    return model._meta.app_label.removeprefix("omni_")


def search(user, query: str, *, limit: int = 20, entity_id: int | None = None) -> list[dict]:
    words = [w for w in query.split() if len(w) > 1]
    if not words:
        return []
    cond = Q(state=AttachmentText.State.OK)
    for w in words:
        cond &= Q(text__icontains=w)
    qs = AttachmentText.objects.filter(cond).select_related("attachment").order_by("-indexed_at")
    if entity_id:
        qs = qs.filter(entity_id=entity_id)
    out, allowed = [], {}
    for row in qs[: limit * 10]:
        model = _model(row.res_model)
        if model is None:
            continue
        if row.res_model not in allowed:
            allowed[row.res_model] = filter_queryset(model.objects.all(), user, f"{_prefix(model)}.view")
        if not allowed[row.res_model].filter(pk=row.res_id).exists():
            continue
        out.append({"id": str(row.attachment_id), "name": row.attachment.name, "module": _prefix(model),
                    "record": f"{row.res_model}:{row.res_id}", "link": _link(model, row.res_id),
                    "snippet": snippet(row.text, query)})
        if len(out) >= limit:
            break
    return out


def provider(*, user, query: str, limit: int):
    from omni.search import Hit
    return [Hit("search_fulltext", "fichier", r["id"], r["name"], r["snippet"][:140], r["link"])
            for r in search(user, query, limit=limit)]


def stats(entity_id: int) -> dict:
    qs = AttachmentText.objects.filter(entity_id=entity_id)
    return {s: qs.filter(state=s).count() for s in AttachmentText.State.values}


def search_view(request):
    """GET search_fulltext/search?q=…&entity=… → files whose content matches, with an excerpt."""
    from django.http import JsonResponse

    from omni.api import _auth
    if denied := _auth(request):
        return denied
    entity = request.GET.get("entity")
    data = search(request.user, request.GET.get("q", ""), limit=min(int(request.GET.get("limit", 20) or 20), 50),
                  entity_id=int(entity) if entity and entity.isdigit() else None)
    return JsonResponse({"data": data})


def stats_view(request):
    from django.http import JsonResponse

    from omni.api import _auth
    from omni.core.permissions import has_perm
    if denied := _auth(request):
        return denied
    entity = int(request.GET.get("entity", 0) or 0)
    if not has_perm(request.user, "search_fulltext.view", entity_id=entity):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse(stats(entity))
