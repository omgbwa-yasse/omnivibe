"""Storage settings and the error paths of filing / destroying (a fake provider stands in for a cloud)."""
from __future__ import annotations
from modules.archives.testing import rule_for

import io

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.archives import storage
from modules.archives.models import Document, DocumentVersion, StorageConfig
from modules.archives.services import archive as svc
from omni.core.permissions import PermissionDenied

from .conftest import PDF, pdf


class FakeProvider(storage.StorageProvider):
    """In-memory provider; `fail` makes the named operation raise."""

    name = "fake"
    label = "Fake"
    fields = [storage.FieldSpec("bucket"), storage.FieldSpec("token", secret=True)]
    blobs: dict[str, bytes] = {}
    fail: set[str] = set()

    def _maybe_fail(self, op: str) -> None:
        if op in self.fail:
            raise storage.StorageError(f"{op} refused")
        if f"{op}!" in self.fail:
            raise RuntimeError(f"{op} crashed")

    def save(self, key, data, size, content_type):
        self._maybe_fail("save")
        self.blobs[key] = data.read()
        return key

    def open(self, ref):
        self._maybe_fail("open")
        yield self.blobs[ref]

    def delete(self, ref):
        self._maybe_fail("delete")
        self.blobs.pop(ref, None)


@pytest.fixture
def fake(monkeypatch):
    FakeProvider.blobs, FakeProvider.fail = {}, set()
    monkeypatch.setitem(storage.REGISTRY, "fake", FakeProvider)
    return FakeProvider


def configure(records, **options):
    return svc.save_storage_config(actor=records.archivist, entity_id=records.hall.id, provider="fake",
                                   options={"bucket": "b", **options}, secrets={"token": "t0k"})


def test_save_config_validates_provider_fields_and_right(records, fake):
    with pytest.raises(ValidationError) as e:
        svc.save_storage_config(actor=records.archivist, entity_id=records.hall.id, provider="nope",
                                options={}, secrets={})
    assert "provider" in e.value.message_dict
    with pytest.raises(ValidationError) as e:
        svc.save_storage_config(actor=records.archivist, entity_id=records.hall.id, provider="fake",
                                options={}, secrets={})
    assert set(e.value.message_dict) == {"bucket", "token"}
    with pytest.raises(PermissionDenied):
        svc.save_storage_config(actor=records.agent, entity_id=records.hall.id, provider="fake",
                                options={"bucket": "b"}, secrets={"token": "t"})


def test_crashing_check_is_reported_not_raised(records, fake):
    fake.fail = {"save!"}
    config = svc.save_storage_config(actor=records.archivist, entity_id=records.hall.id, provider="fake",
                                     options={"bucket": "b"}, secrets={"token": "t"}, activate=False)
    assert not config.last_check_ok and config.last_error.startswith("RuntimeError")
    assert not config.is_active


def test_retest_active_provider(records, fake):
    assert svc.test_storage(actor=records.archivist, entity_id=records.hall.id) is None   # local only
    configure(records)
    fake.fail = {"open"}
    config = svc.test_storage(actor=records.archivist, entity_id=records.hall.id)
    assert config is not None and not config.last_check_ok and "open refused" in config.last_error
    assert not StorageConfig.objects.get(pk=config.pk).last_check_ok


def test_a03_storage_failure_is_a_field_error(records, fake):
    configure(records)
    fake.fail = {"save"}
    with pytest.raises(ValidationError) as e:
        records.file(upload=pdf())
    assert "save refused" in str(e.value.message_dict["file"])
    assert not Document.objects.filter(entity_id=records.hall.id, title="Lettre du ministère").exists()


def test_a03_stored_object_removed_when_version_row_fails(records, fake, monkeypatch):
    configure(records)

    def boom(self, *a, **kw):
        raise RuntimeError("db down")
    monkeypatch.setattr(DocumentVersion, "save", boom)
    with pytest.raises(RuntimeError):
        records.file(upload=pdf())
    assert fake.blobs == {}                     # the orphan object was deleted
    fake.fail = {"delete"}
    with pytest.raises(RuntimeError, match="db down"):   # a failing cleanup never hides the real error
        records.file(upload=pdf())


def test_a09_erase_failure_is_logged(records, fake, caplog, django_capture_on_commit_callbacks):
    configure(records)
    doc = svc.close_document(document=records.file(upload=pdf()), actor=records.archivist)
    Document.objects.filter(pk=doc.pk).update(disposal_due_on=timezone.localdate())
    fake.fail = {"delete"}
    with django_capture_on_commit_callbacks(execute=True):
        svc.destroy_document(document=Document.objects.get(pk=doc.pk), actor=records.archivist, reason="BE-1")
    assert Document.objects.get(pk=doc.pk).status == Document.Status.DESTROYED
    assert "could not be erased" in caplog.text


def test_a01_plan_errors(records):
    with pytest.raises(ValidationError) as e:
        svc.save_node(actor=records.archivist, entity_id=records.hall.id, code="5", title="X", colour="red")
    assert "colour" in e.value.message_dict
    with pytest.raises(ValidationError):
        foreign = svc.save_node(actor=records.outsider, entity_id=records.other.id, code="8", title="Ailleurs",
                                retention_rule_id=rule_for(records.other.id, 1, "destroy").id)
        svc.save_node(actor=records.archivist, entity_id=records.hall.id, node=foreign, title="X")
    with pytest.raises(ValidationError) as e:
        svc.save_node(actor=records.archivist, entity_id=records.hall.id, node=records.mail_node,
                      parent_id=records.mail_node.id)
    assert "parent" in e.value.message_dict


def test_a05_update_rejects_unknown_field_and_inactive_heading(records):
    doc = records.file()
    with pytest.raises(ValidationError) as e:
        svc.update_document(document=doc, actor=records.agent, changes={"status": "kept"})
    assert "status" in e.value.message_dict
    with pytest.raises(ValidationError) as e:
        svc.update_document(document=doc, actor=records.agent, changes={"node_id": 999999})
    assert "node" in e.value.message_dict


def test_a03_inactive_heading_refused(records):
    with pytest.raises(ValidationError) as e:
        records.file(node=type("N", (), {"id": 999999})())
    assert "node" in e.value.message_dict


def test_a06_close_on_29_february(records, monkeypatch):
    import datetime as dt
    records.mail_node.retention_rule = rule_for(records.hall.id, 1, "destroy")
    records.mail_node.save()
    doc = records.file()
    monkeypatch.setattr(timezone, "localdate", lambda *a: dt.date(2028, 2, 29))
    assert svc.close_document(document=doc, actor=records.archivist).disposal_due_on == dt.date(2029, 2, 28)


def test_fake_round_trip(fake):
    p = FakeProvider(options={"bucket": "b"}, secrets={"token": "t"})
    ref = p.save("k", io.BytesIO(PDF), len(PDF), "application/pdf")
    assert b"".join(p.open(ref)) == PDF


def test_p01_upload_limit_per_entity_capped_by_server(records, settings):
    from omni.core import settings as st
    st.set_setting("archives", "upload.max_mb", 1, actor=records.archivist, target_id=records.hall.id)
    big = pdf(content=PDF + b"0" * (1024 * 1024))
    with pytest.raises(ValidationError) as e:
        records.file(upload=big)
    assert " 1 M" in str(e.value)
    settings.OMNI_MAX_UPLOAD_MB = 1
    st.set_setting("archives", "upload.max_mb", 50, actor=records.archivist, target_id=records.hall.id)
    from modules.archives.settings import max_upload_mb
    assert max_upload_mb(records.hall.id) == 1                     # never above the server limit


def test_configuration_checks_c01_c03(records):
    from omni.core.configuration import is_configured, status
    from omni.testing import EntityFactory
    assert [r.code for r in status("archives", records.hall.id) if r.ok] == ["C01", "C02", "C03"]
    assert is_configured("archives", records.hall.id)
    empty = {r.code: r.ok for r in status("archives", EntityFactory().id)}
    assert empty == {"C01": False, "C02": False, "C03": True}
