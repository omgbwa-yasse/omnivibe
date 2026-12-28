"""Evidential archiving (in the spirit of NF Z42-013 / ISO 14641): every archived version is sealed in a chain.

No module changes: the add-on follows the events of module 14 (document.filed, document.versioned) and seals the
new version with the fingerprint module 14 already computed. Each seal hashes its own data together with the
previous seal, so that removing, inserting or changing any of them breaks every later link.

RG01 — a version is sealed once, in the order of filing; the chain of an entity never forks (its head is locked).
RG02 — chain_hash = SHA-256(previous_hash | sequence | document | version | content SHA-256 | time).
RG03 — the verification recomputes the whole chain and re-reads each stored file (P01: all, or a sample of
P02 files); any difference is kept in a check report and notified to the archivists.
RG04 — seals and checks are never modified nor deleted (no update or delete path; PROTECT on the versions).
RG05 — an attestation (PDF) gives for a document its seals and the result of the last check.
"""
from __future__ import annotations

import hashlib
import logging
import random

from django.db import transaction
from django.utils import timezone

from modules.archives.models import Document, DocumentVersion
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import ChainHead, Check, Seal

log = logging.getLogger(__name__)
NAME = "evidential_archiving"


def link(previous: str, sequence: int, document_id, version_number: int, sha: str, at) -> str:
    raw = f"{previous}|{sequence}|{document_id}|{version_number}|{sha}|{at.isoformat()}"
    return hashlib.sha256(raw.encode()).hexdigest()


@transaction.atomic
def seal(version: DocumentVersion) -> Seal:
    existing = Seal.objects.filter(version=version).first()
    if existing:
        return existing
    entity_id = version.document.entity_id
    ChainHead.objects.get_or_create(entity_id=entity_id)
    head = ChainHead.objects.select_for_update().get(entity_id=entity_id)
    at = timezone.now().replace(microsecond=0)
    seq = head.sequence + 1
    h = link(head.last_hash, seq, version.document_id, version.number, version.sha256, at)
    s = Seal.objects.create(entity_id=entity_id, version=version, document_id=version.document_id, sequence=seq,
                            content_sha256=version.sha256, previous_hash=head.last_hash, chain_hash=h, sealed_at=at)
    head.sequence, head.last_hash = seq, h
    head.save(update_fields=["sequence", "last_hash"])
    return s


def on_document(event: str, payload: dict) -> None:
    if not is_enabled(NAME, payload.get("entity_id")):
        return
    for v in DocumentVersion.objects.filter(document_id=payload.get("document_id"), seal__isnull=True) \
            .select_related("document").order_by("number"):
        seal(v)


def seal_backlog(entity_id: int) -> int:
    """Versions filed before the add-on was on, sealed in their filing order."""
    n = 0
    for v in DocumentVersion.objects.filter(document__entity_id=entity_id, seal__isnull=True) \
            .select_related("document").order_by("uploaded_at", "pk"):
        seal(v)
        n += 1
    return n


def _reread(s: Seal) -> str | None:
    """SHA-256 of the stored file now, or None if it is gone."""
    from modules.archives.storage import for_version
    v = s.version
    if not v.storage_ref:
        return None
    try:
        digest = hashlib.sha256()
        for chunk in for_version(v).open(v.storage_ref):
            digest.update(chunk)
        return digest.hexdigest()
    except Exception:  # noqa: BLE001 — unreachable provider: counted as missing
        return None


def verify(entity_id: int, *, sample: int | None = None) -> Check:
    seals = list(Seal.objects.filter(entity_id=entity_id).select_related("version").order_by("sequence"))
    broken, altered, missing = [], [], []
    previous = "0" * 64
    for n, s in enumerate(seals, 1):
        expected = link(previous, s.sequence, s.document_id, s.version.number, s.content_sha256, s.sealed_at)
        if s.sequence != n or s.previous_hash != previous or s.chain_hash != expected \
                or s.content_sha256 != s.version.sha256:
            broken.append(s.sequence)
        previous = s.chain_hash
    full = bool(get_setting(NAME, "reread_all", entity=entity_id))
    size = sample if sample is not None else int(get_setting(NAME, "sample_size", entity=entity_id) or 50)
    targets = seals if full or len(seals) <= size else random.sample(seals, size)  # noqa: S311 — not security
    for s in targets:
        if s.version.document.status == "destroyed" or not s.version.storage_ref:
            continue  # destroyed under the retention rules: the fingerprint stays as proof
        now = _reread(s)
        if now is None:
            missing.append(s.sequence)
        elif now != s.content_sha256:
            altered.append(s.sequence)
    check = Check.objects.create(entity_id=entity_id, checked=len(seals), broken_chain=broken, altered_files=altered,
                                 missing_files=missing, ok=not (broken or altered or missing))
    if not check.ok:
        _alert(entity_id, check)
    return check


def _alert(entity_id: int, check: Check) -> None:
    from modules.notifications.models import Notification
    from omni.core.permissions import entity_members, has_perm
    users = [u for u in entity_members(entity_id) if has_perm(u, "evidential_archiving.manage", entity_id=entity_id)]
    for u in users:
        Notification.objects.create(entity_id=entity_id, recipient=u, kind="evidential_check", event="evidential.check",
                                    title="Archivage probant : écart détecté lors de la vérification",
                                    link="/apps/evidential_archiving", object_type="evidential_check",
                                    object_id=str(check.pk))


def attestation(document: Document) -> bytes:
    from modules.documents.services import render_pdf
    seals = Seal.objects.filter(document_id=document.pk).select_related("version").order_by("sequence")
    last = Check.objects.filter(entity_id=document.entity_id).first()
    lines = [f"Document : {document.title}", f"Référence : {document.pk}", ""]
    for s in seals:
        lines += [f"Version {s.version.number} — {s.version.filename}",
                  f"  Empreinte SHA-256 du fichier : {s.content_sha256}",
                  f"  Scellé n° {s.sequence} le {timezone.localtime(s.sealed_at):%d/%m/%Y %H:%M:%S}",
                  f"  Maillon de la chaîne : {s.chain_hash}", ""]
    if last:
        lines.append(f"Dernière vérification de la chaîne : {timezone.localtime(last.at):%d/%m/%Y %H:%M} — "
                     + ("intègre" if last.ok else "ÉCART DÉTECTÉ"))
    return render_pdf(entity_id=document.entity_id, body="\n".join(lines), title="Attestation d'intégrité")


def attestation_view(request, document_id):
    from django.http import HttpResponse, JsonResponse

    from modules.archives.permissions import VIEW
    from omni.api import _auth
    from omni.core.permissions import has_perm
    if denied := _auth(request):
        return denied
    doc = Document.objects.filter(pk=document_id).first()
    if doc is None or not has_perm(request.user, VIEW, entity_id=doc.entity_id):
        return JsonResponse({"message": "Not found"}, status=404)
    resp = HttpResponse(attestation(doc), content_type="application/pdf")
    resp["Content-Disposition"] = 'inline; filename="attestation.pdf"'
    return resp


def status_view(request):
    from django.http import JsonResponse

    from omni.api import _auth
    from omni.core.permissions import has_perm
    if denied := _auth(request):
        return denied
    raw = request.GET.get("entity", "")
    if not raw.isdigit() or not has_perm(request.user, "evidential_archiving.view", entity_id=int(raw)):
        return JsonResponse({"message": "Forbidden"}, status=403)
    entity_id = int(raw)
    head = ChainHead.objects.filter(entity_id=entity_id).first()
    checks = [{"at": c.at.isoformat(), "ok": c.ok, "checked": c.checked, "broken": c.broken_chain,
               "altered": c.altered_files, "missing": c.missing_files}
              for c in Check.objects.filter(entity_id=entity_id)[:20]]
    return JsonResponse({"seals": head.sequence if head else 0, "head": head.last_hash if head else "",
                         "unsealed": DocumentVersion.objects.filter(document__entity_id=entity_id,
                                                                    seal__isnull=True).count(),
                         "checks": checks})
