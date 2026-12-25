"""Redundancy of the storage spaces: a space can have mirrors (other NAS, a cloud bucket…).

- write: the file goes to the space, then one `StorageCopy` per active mirror. Mode `sync` copies before
  confirming (a failed copy cancels the write); mode `async` (default) copies after the commit, in the
  background (Celery when REDIS_URL is set, else a thread; `OMNI_STORAGE_REPLICATE_SYNC` = inline, tests);
- read: from the space; if it is unreachable, from the first done copy (content checked against SHA-256);
- delete: the space and every copy;
- `sync_all()` (command `storage_sync`, scheduled): retries pending / failed copies, checks every space,
  verifies a sample of copies and adds the missing ones (new mirror, mirror back after a failure).

Files written before the mirror existed are copied by `backfill(space)`, from the file sources that the
applications declare with `register_source()` (core record attachments and archive versions are built in).
"""
from __future__ import annotations

import hashlib
import io
import logging
import threading
from collections.abc import Callable, Iterable, Iterator

from django.conf import settings
from django.db import close_old_connections, transaction
from django.utils import timezone

from . import StorageError, StorageProvider

logger = logging.getLogger("omni.storage")
MAX_ATTEMPTS = 10

# A file source yields (ref, mime) of the files that live on a space: fn(space) -> iterable.
_SOURCES: list[Callable] = []


def register_source(fn: Callable) -> Callable:
    _SOURCES.append(fn)
    return fn


class MirroredProvider(StorageProvider):
    """The provider of a space that has mirrors. Same interface as any provider."""

    def __init__(self, space):
        super().__init__()
        self.space = space
        self.primary = space.raw_provider()
        self.name = space.provider
        self.label = space.name

    def save(self, key, data, size, mime_type):
        from omni.core.models import StorageCopy
        content = data.read()
        digest = hashlib.sha256(content).hexdigest()
        ref = self.primary.save(key, io.BytesIO(content), len(content), mime_type)
        copies = []
        for target in self.space.mirrors.filter(is_active=True):
            copy, __ = StorageCopy.objects.update_or_create(
                space=self.space, ref=ref, target=target,
                defaults={"sha256": digest, "size": len(content), "mime": mime_type or "",
                          "status": StorageCopy.PENDING, "attempts": 0, "last_error": "", "target_ref": ""})
            copies.append(copy)
        if self.space.mirror_mode == "sync":
            for copy in copies:
                _copy(copy, content)
            failed = [c for c in copies if c.status != StorageCopy.DONE]
            if failed:
                self._undo(ref, copies)
                raise StorageError(f"Copy to “{failed[0].target.name}” failed: {failed[0].last_error}")
        elif copies:
            ids = [c.pk for c in copies]
            transaction.on_commit(lambda: replicate_later(ids))
        return ref

    def _undo(self, ref, copies) -> None:
        for c in copies:
            if c.target_ref:
                try:
                    c.target.raw_provider().delete(c.target_ref)
                except (StorageError, OSError):
                    pass
            c.delete()
        try:
            self.primary.delete(ref)
        except (StorageError, OSError):
            pass

    def open(self, ref) -> Iterator[bytes]:
        from omni.core.models import StorageCopy
        try:
            return _eager(self.primary.open(ref))
        except (StorageError, OSError) as first:
            for c in StorageCopy.objects.filter(space=self.space, ref=ref, status=StorageCopy.DONE,
                                                target__is_active=True).select_related("target"):
                try:
                    content = b"".join(c.target.raw_provider().open(c.target_ref))
                except (StorageError, OSError):
                    continue
                if c.sha256 and hashlib.sha256(content).hexdigest() != c.sha256:
                    continue
                logger.warning("storage: %s unreachable, read from copy on %s", self.space, c.target)
                return iter([content])
            raise first

    def delete(self, ref):
        from omni.core.models import StorageCopy
        for c in StorageCopy.objects.filter(space=self.space, ref=ref).select_related("target"):
            if c.target_ref:
                try:
                    c.target.raw_provider().delete(c.target_ref)
                except (StorageError, OSError) as e:
                    logger.warning("storage: copy %s not deleted (%s)", c.pk, e)
            c.delete()
        self.primary.delete(ref)

    def check(self) -> None:
        self.primary.check()


def _eager(chunks: Iterable[bytes]) -> Iterator[bytes]:
    """Read the first chunk now, so an unreachable server fails here (and the copy can take over)."""
    it = iter(chunks)
    try:
        first = next(it)
    except StopIteration:
        return iter(())

    def rest():
        yield first
        yield from it
    return rest()


def _read_source(copy) -> bytes:
    """The content to copy: from the space, else from another done copy; checked against SHA-256."""
    from omni.core.models import StorageCopy
    candidates = [lambda: copy.space.raw_provider().open(copy.ref)]
    for other in StorageCopy.objects.filter(space=copy.space, ref=copy.ref, status=StorageCopy.DONE) \
            .exclude(pk=copy.pk).select_related("target"):
        candidates.append(lambda o=other: o.target.raw_provider().open(o.target_ref))
    error: Exception | None = None
    for read in candidates:
        try:
            content = b"".join(read())
        except (StorageError, OSError) as e:
            error = e
            continue
        if copy.sha256 and hashlib.sha256(content).hexdigest() != copy.sha256:
            error = StorageError("content differs from its fingerprint")
            continue
        return content
    raise error or StorageError("no readable source")


def _copy(copy, content: bytes | None = None) -> bool:
    """Write one copy; True when done. Errors are kept on the row."""
    from omni.core.models import StorageCopy
    copy.attempts += 1
    try:
        if content is None:
            content = _read_source(copy)
        if not copy.sha256:
            copy.sha256 = hashlib.sha256(content).hexdigest()
            copy.size = len(content)
        key = copy.ref if not copy.ref.startswith("/") else copy.ref.lstrip("/")
        copy.target_ref = copy.target.raw_provider().save(key, io.BytesIO(content), len(content),
                                                          copy.mime or "application/octet-stream")
        copy.status, copy.last_error, copy.verified_at = StorageCopy.DONE, "", timezone.now()
    except (StorageError, OSError) as e:
        copy.status, copy.last_error = StorageCopy.FAILED, str(e)[:500]
    copy.save()
    return copy.status == StorageCopy.DONE


def replicate(ids: Iterable[int]) -> int:
    from omni.core.models import StorageCopy
    done = 0
    for copy in StorageCopy.objects.filter(pk__in=list(ids)).exclude(status=StorageCopy.DONE) \
            .select_related("space", "target"):
        done += _copy(copy)
    return done


def replicate_later(ids: list[int]) -> None:
    if getattr(settings, "OMNI_STORAGE_REPLICATE_SYNC", False):
        replicate(ids)
        return
    if getattr(settings, "REDIS_URL", ""):
        from modules.organizations.tasks import replicate_copies
        replicate_copies.delay(ids)
        return

    def run():
        try:
            replicate(ids)
        finally:
            close_old_connections()
    threading.Thread(target=run, name="omni-storage-copies", daemon=True).start()


def backfill(space) -> int:
    """Create the missing copies of the files already on `space` (from the declared file sources)."""
    from omni.core.models import StorageCopy
    targets = list(space.mirrors.filter(is_active=True))
    if not targets:
        return 0
    created = 0
    for source in _SOURCES:
        for ref, mime in source(space):
            if not ref:
                continue
            for target in targets:
                __, new = StorageCopy.objects.get_or_create(space=space, ref=ref, target=target,
                                                            defaults={"mime": mime or ""})
                created += new
    return created


def health(space) -> dict:
    from django.db.models import Count
    from omni.core.models import StorageCopy
    counts = dict(StorageCopy.objects.filter(space=space).values_list("status").annotate(n=Count("id")))
    return {"done": counts.get("done", 0), "pending": counts.get("pending", 0), "failed": counts.get("failed", 0)}


def check_space(space) -> None:
    try:
        space.raw_provider().check()
        space.last_check_ok, space.last_error = True, ""
    except (StorageError, OSError) as e:
        space.last_check_ok, space.last_error = False, str(e)[:500]
    space.last_check_at = timezone.now()
    space.save(update_fields=["last_check_ok", "last_error", "last_check_at"])


def sync_all(verify_sample: int = 20, entity_id: int | None = None) -> dict:
    """Scheduled maintenance: check spaces, add missing copies, retry, verify a sample."""
    from omni.core.models import StorageCopy, StorageSpace
    spaces = StorageSpace.objects.filter(is_active=True)
    if entity_id:
        spaces = spaces.filter(entity_id=entity_id)
    out = {"checked": 0, "added": 0, "copied": 0, "corrupt": 0}
    for space in spaces:
        check_space(space)
        out["checked"] += 1
        out["added"] += backfill(space)
    todo = StorageCopy.objects.filter(space__in=spaces, target__is_active=True, attempts__lt=MAX_ATTEMPTS) \
        .exclude(status=StorageCopy.DONE).values_list("pk", flat=True)
    out["copied"] = replicate(list(todo))
    for copy in StorageCopy.objects.filter(space__in=spaces, status=StorageCopy.DONE) \
            .select_related("target").order_by("verified_at")[:verify_sample]:
        try:
            content = b"".join(copy.target.raw_provider().open(copy.target_ref))
            ok = not copy.sha256 or hashlib.sha256(content).hexdigest() == copy.sha256
        except (StorageError, OSError):
            continue  # unreachable: the check of the space reports it
        if ok:
            copy.verified_at = timezone.now()
            copy.save(update_fields=["verified_at"])
        else:
            out["corrupt"] += 1
            copy.status, copy.attempts, copy.last_error = StorageCopy.PENDING, 0, "corrupt copy, to rewrite"
            copy.save(update_fields=["status", "attempts", "last_error"])
    return out


# ── built-in file sources ─────────────────────────────────────────────────────────────────────────
@register_source
def _record_attachments(space):
    from omni.core.models import RecordAttachment
    return RecordAttachment.objects.filter(where=f"space:{space.pk}").exclude(storage_ref="") \
        .values_list("storage_ref", "mime").iterator()


@register_source
def _archive_versions(space):
    from django.apps import apps
    try:
        model = apps.get_model("omni_archives", "DocumentVersion")
    except LookupError:
        return []
    return model.objects.filter(provider=f"space:{space.pk}").exclude(storage_ref="") \
        .values_list("storage_ref", "mime_type").iterator()
