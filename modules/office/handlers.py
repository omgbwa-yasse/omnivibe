"""Notifications of the comments and shares written from the generic lists, and copies of the files (storage)."""
from omni.storage.replication import register_source


@register_source
def _files(space):
    from .models import Asset, Document
    where = f"space:{space.pk}"
    yield from Document.objects.filter(where=where).exclude(storage_ref="").values_list("storage_ref", "mime")
    yield from Asset.objects.filter(where=where).values_list("storage_ref", "mime")
