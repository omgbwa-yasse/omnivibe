"""Document control (ISO 9001 § 7.5.2 and 7.5.3).

RG01 — versions are numbered 1, 2, 3… per document; one draft at a time.
RG02 — circuit: the author writes, someone else checks (`check`), a third person or the document owner approves
       (`approve`): the approver is never the author; in force, the previous version becomes obsolete.
RG03 — a version in force is frozen; only a new version changes the document.
RG04 — the readers named on the document acknowledge each version in force (`read`); `pending(user)` lists what
       they still have to read; the event quality_documents.published notifies them.
RG05 — review: the version in force is reviewed within the document's interval; the daily task
       quality_documents_reviews raises quality_documents.review_due once per overdue document.
"""
from __future__ import annotations

import datetime as dt

from django.db.models import Max
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils import timezone

from omni.sector import RuleError, emit, transition

from .models import Document, Reading, Version

V = Version.State


def _add_months(d: dt.date, n: int) -> dt.date:
    y, m = divmod(d.month - 1 + n, 12)
    return dt.date(d.year + y, m + 1, min(d.day, 28))


@receiver(pre_save, sender=Version)
def _guard(sender, instance: Version, **_):
    if not instance.pk:
        if Version.objects.filter(document=instance.document, state__in=(V.DRAFT, V.TO_APPROVE)).exists():
            raise RuleError("RG01", "A draft of this document is already in progress.")
        instance.entity_id = instance.document.entity_id
        last = Version.objects.filter(document=instance.document).aggregate(n=Max("number"))["n"] or 0
        instance.number = last + 1
        return
    old = Version.objects.get(pk=instance.pk)
    if old.state in (V.IN_FORCE, V.OBSOLETE) and (old.content != instance.content or old.changes != instance.changes
                                                   or old.file != instance.file):
        raise RuleError("RG03", "A version in force is frozen: write a new version.")


def check(v: Version, *, actor=None, **_):
    if actor is not None and actor.pk == v.author_id:
        raise RuleError("RG02", "The author does not check their own version.")
    if not (v.content.strip() or v.file):
        raise RuleError("RG02", "The version has no content.", "content")
    transition(v, V.TO_APPROVE, allowed=(V.DRAFT,), action="check")
    v.checked_by = actor
    v.save()
    return v


def approve(v: Version, *, actor=None, **_):
    if actor is not None and actor.pk == v.author_id:
        raise RuleError("RG02", "The author does not approve their own version.")
    transition(v, V.IN_FORCE, allowed=(V.TO_APPROVE,), action="approve")
    v.approved_by, v.approved_on = actor, timezone.localdate()
    v.save()
    Version.objects.filter(document=v.document, state=V.IN_FORCE).exclude(pk=v.pk).update(state=V.OBSOLETE)
    d = v.document
    d.current, d.review_due_on = v, _add_months(v.approved_on, d.review_months)
    d.save(update_fields=["current", "review_due_on"])
    emit("quality_documents.published", v, code=d.code, version=v.number,
         recipient_ids=list(d.readers.values_list("pk", flat=True)), title=f"{d.code} v{v.number} : à lire")
    return v


def reject(v: Version, *, actor=None, reason: str = "", **_):
    transition(v, V.REJECTED, allowed=(V.DRAFT, V.TO_APPROVE), action="reject")
    v.save()
    return v


def read(v: Version, *, actor=None, **_):
    if v.state != V.IN_FORCE:
        raise RuleError("RG04", "Only the version in force is acknowledged.")
    if actor is None:
        raise RuleError("RG04", "Sign in to acknowledge.")
    Reading.objects.get_or_create(entity_id=v.entity_id, version=v, user=actor)
    return v


def reviewed(d: Document, *, actor=None, **_):
    """The owner confirms the version in force is still right: next review date pushed."""
    if d.current_id is None:
        raise RuleError("RG05", "No version in force.")
    d.review_due_on = _add_months(timezone.localdate(), d.review_months)
    d.save(update_fields=["review_due_on"])
    return d


def pending(user, entity_id: int):
    docs = Document.objects.filter(entity_id=entity_id, readers=user, current__isnull=False)
    return [d for d in docs if not Reading.objects.filter(version_id=d.current_id, user=user).exists()]


def reviews(today=None) -> int:
    today = today or timezone.localdate()
    n = 0
    for d in Document.objects.filter(current__isnull=False, review_due_on__lt=today):
        emit("quality_documents.review_due", d, code=d.code, recipient_ids=[d.owner_id],
             title=f"{d.code} : revue périodique à faire")
        n += 1
    return n
