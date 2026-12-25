"""Storage spaces of the core: where applications put their files.

An entity declares any number of spaces (local disk, S3, OneDrive, Google Drive, WebDAV… — each provider
is an add-on that calls `register()`), marks one as the default, and assigns a space to an application or
to one need of an application (`app`, `purpose`). `for_app()` picks the space for new files; a file keeps
the reference of the space that holds it (`space_ref()`), so moving an application to another space later
never breaks reading older files.
"""
from __future__ import annotations

import io
import uuid
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import IO, ClassVar

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage


class StorageError(Exception):
    """Raised by providers; the message is shown to the archivist (no secret inside)."""


@dataclass(frozen=True)
class FieldSpec:
    """A configuration field of a provider. Secret fields are encrypted and never sent back."""
    name: str
    secret: bool = False
    required: bool = True
    kind: str = "text"          # text | password | textarea | number | checkbox
    default: str = ""


@dataclass
class StorageProvider:
    """Base class. `options`: plain settings; `secrets`: decrypted credentials."""
    options: dict = field(default_factory=dict)
    secrets: dict = field(default_factory=dict)

    name: ClassVar[str] = ""
    label: ClassVar[str] = ""
    fields: ClassVar[list[FieldSpec]] = []

    # ── to implement ────────────────────────────────────────────────────────────────────
    def save(self, key: str, data: IO[bytes], size: int, mime_type: str) -> str:
        """Store `data` under the logical `key`; return the reference to keep (path, id…)."""
        raise NotImplementedError

    def open(self, ref: str) -> Iterator[bytes]:
        """Yield the content in chunks."""
        raise NotImplementedError

    def delete(self, ref: str) -> None:
        raise NotImplementedError

    # ── shared ──────────────────────────────────────────────────────────────────────────
    def check(self) -> None:
        """Write, read back and delete a probe; raise StorageError with a readable message."""
        payload = b"omni-probe"
        ref = self.save(f"_omni_probe/{uuid.uuid4().hex}", io.BytesIO(payload), len(payload), "text/plain")
        try:
            if b"".join(self.open(ref)) != payload:
                raise StorageError("The probe file read back differs from what was written.")
        finally:
            self.delete(ref)

    def opt(self, name: str, default: str = "") -> str:
        if not default:
            default = next((f.default for f in self.fields if f.name == name), "")
        return str(self.options.get(name) or default).strip()

    def secret(self, name: str) -> str:
        return str(self.secrets.get(name) or "").strip()


class LocalProvider(StorageProvider):
    """Built-in: a folder of the server (MEDIA_ROOT). Fine for one server; not for a cluster."""
    name = "local"
    label = "Local server disk"
    fields: ClassVar[list[FieldSpec]] = []

    def _storage(self) -> FileSystemStorage:
        return FileSystemStorage(location=settings.MEDIA_ROOT)

    def save(self, key, data, size, mime_type):
        return self._storage().save(key, ContentFile(data.read()))

    def open(self, ref):
        with self._storage().open(ref, "rb") as fh:
            while chunk := fh.read(64 * 1024):
                yield chunk

    def delete(self, ref):
        self._storage().delete(ref)


REGISTRY: dict[str, type[StorageProvider]] = {LocalProvider.name: LocalProvider}


def register(provider: type[StorageProvider]) -> None:
    REGISTRY[provider.name] = provider


def build(name: str, options: dict | None = None, secrets: dict | None = None) -> StorageProvider:
    cls = REGISTRY.get(name)
    if cls is None:
        raise StorageError(f"Storage provider “{name}” is not installed.")
    return cls(options=options or {}, secrets=secrets or {})



def manager_can(user, entity_id: int) -> bool:
    """Who configures the spaces of an entity: its structure administrators."""
    from omni.core.permissions import has_perm
    return bool(getattr(user, "is_superuser", False)
                or has_perm(user, "organizations.manage_structure", entity_id=entity_id))


def for_app(entity_id: int, app: str, purpose: str = ""):
    """(space or None, provider) for new files of `app` (and `purpose`): assignment for the need, then for
    the application, then the entity's default space, else the local disk."""
    from omni.core.models import StorageAssignment, StorageSpace
    rows = {(a.purpose): a.space for a in StorageAssignment.objects.filter(
        entity_id=entity_id, app=app, purpose__in={purpose, ""}, space__is_active=True).select_related("space")}
    space = rows.get(purpose) or rows.get("")
    if space is None:
        space = StorageSpace.objects.filter(entity_id=entity_id, is_default=True, is_active=True).first()
    return (space, space.provider_instance()) if space else (None, build(LocalProvider.name))


def space_ref(space) -> str:
    """What a file remembers about where it lives: `space:<id>`, or `local`."""
    return f"space:{space.pk}" if space else LocalProvider.name


def from_ref(ref: str, entity_id: int) -> StorageProvider:
    """The provider of a stored file, from `space_ref()` (a space of the same entity only)."""
    from omni.core.models import StorageSpace
    if ref.startswith("space:"):
        space = StorageSpace.objects.filter(pk=int(ref[6:]), entity_id=entity_id).first()
        if space is None:
            raise StorageError("The storage space of this file no longer exists.")
        return space.provider_instance()
    return build(ref or LocalProvider.name)
