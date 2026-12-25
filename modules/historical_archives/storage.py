"""Protected file storage of module 136 (T12).

When module 14 Archives is installed its storage layer is reused (local disk, S3, WebDAV… add-ons and the
entity's active configuration); otherwise files go to a private folder of the server. Files are never served
by a public URL: the API streams them after checking the rights (urls.py, `content`)."""

from __future__ import annotations

import io

from django.apps import apps
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage

LOCAL = "local"


def _local() -> FileSystemStorage:
    return FileSystemStorage(location=settings.MEDIA_ROOT)


def _records_installed() -> bool:
    return apps.is_installed("modules.archives")


def save(entity_id: int, key: str, content: bytes, mime_type: str) -> tuple[str, str]:
    """Store `content` under the logical `key`; returns (provider, reference)."""
    if _records_installed():
        from modules.archives import storage as records  # public storage interface of module 14
        provider = records.for_entity(entity_id)
        return provider.name, provider.save(key, io.BytesIO(content), len(content), mime_type or "")
    return LOCAL, _local().save(key, ContentFile(content))


def read(entity_id: int, provider: str, ref: str) -> bytes:
    if provider != LOCAL and _records_installed():
        from modules.archives import storage as records
        from modules.archives.models import StorageConfig
        config = StorageConfig.objects.filter(entity_id=entity_id, provider=provider).first()
        backend = config.provider_instance() if config else records.build(provider)
        return b"".join(backend.open(ref))
    with _local().open(ref, "rb") as fh:
        return fh.read()
