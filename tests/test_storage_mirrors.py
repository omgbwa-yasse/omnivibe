"""Redundancy of the storage spaces: copies on several NAS, read fallback, retries, backfill, API."""
import io
from typing import ClassVar

import pytest
from rest_framework.test import APIClient

from omni import storage
from omni.core.models import StorageCopy, StorageSpace
from omni.sector_testing import shop_world
from omni.storage.replication import MirroredProvider, backfill, sync_all
from omni.testing import PositionFactory, UnitFactory, holder

pytestmark = pytest.mark.django_db

DISKS: dict[str, dict[str, bytes]] = {}
DOWN: set[str] = set()


class FakeNas(storage.StorageProvider):
    """A NAS in memory; `disk` names it, DOWN makes it unreachable."""
    name = "fakenas"
    label = "Fake NAS"
    fields: ClassVar[list[storage.FieldSpec]] = [storage.FieldSpec("disk")]

    def _disk(self):
        if self.opt("disk") in DOWN:
            raise storage.StorageError(f"{self.opt('disk')} unreachable")
        return DISKS.setdefault(self.opt("disk"), {})

    def save(self, key, data, size, mime_type):
        self._disk()[key] = data.read()
        return key

    def open(self, ref):
        disk = self._disk()
        if ref not in disk:
            raise storage.StorageError("missing")
        return iter([disk[ref]])

    def delete(self, ref):
        self._disk().pop(ref, None)


@pytest.fixture(autouse=True)
def fake_nas(settings):
    storage.register(FakeNas)
    DISKS.clear()
    DOWN.clear()
    settings.OMNI_STORAGE_REPLICATE_SYNC = True
    yield
    storage.REGISTRY.pop("fakenas", None)


def _space(entity, name, **kw):
    return StorageSpace.objects.create(entity=entity, name=name, provider="fakenas", options={"disk": name}, **kw)


def _save(space, key, content=b"hello"):
    return space.provider_instance().save(key, io.BytesIO(content), len(content), "text/plain")


def test_async_copies_and_read_fallback(django_capture_on_commit_callbacks):
    w = shop_world()
    nas1, nas2, nas3 = (_space(w.entity, n) for n in ("nas1", "nas2", "nas3"))
    nas1.mirrors.set([nas2, nas3])
    assert isinstance(nas1.provider_instance(), MirroredProvider)
    with django_capture_on_commit_callbacks(execute=True):
        ref = _save(nas1, "a/b.txt")
    assert DISKS["nas2"]["a/b.txt"] == DISKS["nas3"]["a/b.txt"] == b"hello"
    assert StorageCopy.objects.filter(status="done").count() == 2

    DOWN.add("nas1")  # the main NAS fails: the file is read from a copy
    assert b"".join(nas1.provider_instance().open(ref)) == b"hello"
    DISKS["nas2"]["a/b.txt"] = b"tampered"  # a corrupt copy is skipped (fingerprint)
    assert b"".join(nas1.provider_instance().open(ref)) == b"hello"
    DOWN.update({"nas3"})
    with pytest.raises(storage.StorageError):
        b"".join(nas1.provider_instance().open(ref))

    DOWN.clear()
    nas1.provider_instance().delete(ref)
    assert not any("a/b.txt" in DISKS[d] for d in DISKS) and not StorageCopy.objects.exists()


def test_failed_copy_is_retried_and_corrupt_one_rewritten(django_capture_on_commit_callbacks):
    w = shop_world()
    nas1, nas2 = _space(w.entity, "nas1"), _space(w.entity, "nas2")
    nas1.mirrors.set([nas2])
    DOWN.add("nas2")
    with django_capture_on_commit_callbacks(execute=True):
        _save(nas1, "f.txt")  # the write is accepted, the copy waits
    copy = StorageCopy.objects.get()
    assert copy.status == "failed" and "unreachable" in copy.last_error

    DOWN.clear()
    out = sync_all()
    assert out["copied"] == 1 and StorageCopy.objects.get().status == "done"

    DISKS["nas2"]["f.txt"] = b"bitrot"
    assert sync_all()["corrupt"] == 1
    assert sync_all()["copied"] == 1 and DISKS["nas2"]["f.txt"] == b"hello"


def test_sync_mode_refuses_the_write_when_a_copy_fails():
    w = shop_world()
    nas1, nas2 = _space(w.entity, "nas1", mirror_mode="sync"), _space(w.entity, "nas2")
    nas1.mirrors.set([nas2])
    DOWN.add("nas2")
    with pytest.raises(storage.StorageError, match="nas2"):
        _save(nas1, "g.txt")
    assert "g.txt" not in DISKS.get("nas1", {}) and not StorageCopy.objects.exists()
    DOWN.clear()
    _save(nas1, "g.txt")
    assert DISKS["nas2"]["g.txt"] == b"hello"


def test_backfill_copies_older_attachments():
    from omni.core.models import RecordAttachment
    w = shop_world()
    nas1, nas2 = _space(w.entity, "nas1"), _space(w.entity, "nas2")
    _save(nas1, "old.txt", b"old")  # written before the mirror existed
    RecordAttachment.objects.create(entity=w.entity, res_model="sales.salesdocument", res_id="1",
                                    where=f"space:{nas1.pk}", storage_ref="old.txt", name="old.txt", mime="text/plain")
    nas1.mirrors.set([nas2])
    assert backfill(nas1) == 1 and backfill(nas1) == 0
    sync_all()
    assert DISKS["nas2"]["old.txt"] == b"old"


def _client(user):
    from rest_framework.authtoken.models import Token
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")
    return c


def test_api_mirrors():
    w = shop_world()
    admin = holder(PositionFactory(unit=UnitFactory(entity=w.entity), title="DSI"), "organizations.manage_structure")
    c = _client(admin)
    ids = [c.post("/api/v1/storage/spaces", {"entity_id": w.entity.pk, "name": n, "provider": "fakenas",
                                             "options": {"disk": n}}, format="json").json()["id"]
           for n in ("nas1", "nas2")]
    r = c.post("/api/v1/storage/spaces", {"entity_id": w.entity.pk, "name": "nas3", "provider": "fakenas",
                                          "options": {"disk": "nas3"}, "mirror_ids": ids, "mirror_mode": "sync"},
               format="json")
    assert r.status_code == 201 and sorted(r.json()["mirror_ids"]) == sorted(ids) and r.json()["mirror_mode"] == "sync"
    nas3 = r.json()["id"]
    r = c.patch(f"/api/v1/storage/spaces/{ids[0]}", {"mirror_ids": [nas3]}, format="json")
    assert r.status_code == 400  # loop nas3 → nas1 → nas3
    assert StorageSpace.objects.get(pk=ids[0]).mirrors.count() == 0
    r = c.post(f"/api/v1/storage/spaces/{nas3}/sync")
    assert r.status_code == 200 and r.json()["copies"] == {"done": 0, "pending": 0, "failed": 0}
