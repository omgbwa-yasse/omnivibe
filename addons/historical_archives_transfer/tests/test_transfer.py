"""Add-on "Transfers from current archives" (14 → 136): candidates, proposal, file copy with checksum,
integration, refusal, automatic proposal, inactive while 14 is not configured."""
from __future__ import annotations
from modules.archives.testing import rule_for

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from addons.historical_archives_transfer import services as t
from addons.historical_archives_transfer.models import TransferredRecord
from modules.archives import permissions as AP
from modules.archives.models import Document
from modules.archives.services import archive as archives
from modules.historical_archives.models import DescriptionLevel, DescriptionUnit, DigitalObject, TransferSlip
from modules.historical_archives.workflows import slip_flow
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UserFactory, holder
from omni.vertical_testing import module_perms, world

PDF = b"%PDF-1.4 deliberation\n%%EOF\n"


def kept_document(w, title="Délibération 1998"):
    doc = archives.file_document(actor=w.archivist, entity_id=w.a.pk, node_id=w.node.pk, title=title,
                                 upload=SimpleUploadedFile("delib.pdf", PDF, content_type="application/pdf"),
                                 document_date=dt.date(1998, 3, 2))
    archives.close_document(document=doc, actor=w.archivist)
    Document.objects.filter(pk=doc.pk).update(disposal_due_on=timezone.localdate() - dt.timedelta(days=1))
    doc.refresh_from_db()
    return archives.keep_document(document=doc, actor=w.archivist)


@pytest.fixture
def w(db):
    w = world("historical_archives")
    w.archivist = holder(PositionFactory(unit=w.unit, title="Archiviste"), *AP.ALL,
                         *module_perms("historical_archives"))
    w.node = archives.save_node(actor=w.archivist, entity_id=w.a.pk, code="1.1", title="Délibérations",
                                retention_rule_id=rule_for(w.a.pk, 10, "keep").id)
    w.fonds = DescriptionUnit.objects.create(entity=w.a, reference_code="1D", title="Conseil municipal",
                                             level=DescriptionLevel.objects.get(entity=w.a, code="fonds"))
    return w


def test_candidates_and_full_transfer(w):
    doc = kept_document(w)
    assert [d.pk for d in t.candidates(w.a.pk)] == [doc.pk]
    slip = t.propose(entity_id=w.a.pk, document_ids=[str(doc.pk)], parent_unit_id=w.fonds.pk, actor=w.archivist)
    assert slip.source == "records" and slip.lines.get().expected_sha256
    assert list(t.candidates(w.a.pk)) == []                     # proposed once only
    for step in ("receive", "check", "accept", "integrate"):
        slip = slip_flow.run(slip, step, actor=w.archivist)
    line = slip.lines.get()
    assert line.fixity == "ok" and line.received_sha256 == line.expected_sha256
    obj = DigitalObject.objects.get(unit=line.unit)
    assert obj.origin == "transfer" and obj.sha256 == line.expected_sha256
    from modules.historical_archives.storage import read
    assert read(w.a.pk, obj.provider, obj.storage_ref) == PDF
    assert Document.objects.filter(pk=doc.pk).exists()          # copied, never moved


def test_integration_stamps_records(w, django_capture_on_commit_callbacks):
    doc = kept_document(w)
    slip = t.propose(entity_id=w.a.pk, document_ids=[str(doc.pk)], parent_unit_id=w.fonds.pk, actor=w.archivist)
    with django_capture_on_commit_callbacks(execute=True):
        for step in ("receive", "check", "accept", "integrate"):
            slip = slip_flow.run(slip, step, actor=w.archivist)
    assert TransferredRecord.objects.get(document_id=str(doc.pk)).integrated_at is not None


def test_refused_slip_releases_records(w, django_capture_on_commit_callbacks):
    doc = kept_document(w)
    slip = t.propose(entity_id=w.a.pk, document_ids=[str(doc.pk)], actor=w.archivist)
    with django_capture_on_commit_callbacks(execute=True):
        slip_flow.run(slip, "refuse", actor=w.archivist, data={"reason": "Doublon"})
    assert [d.pk for d in t.candidates(w.a.pk)] == [doc.pk]


def test_propose_refuses_unready_or_without_right(w):
    doc = archives.file_document(actor=w.archivist, entity_id=w.a.pk, node_id=w.node.pk, title="Encore actif",
                                 upload=SimpleUploadedFile("a.pdf", PDF, content_type="application/pdf"))
    with pytest.raises(ValidationError):
        t.propose(entity_id=w.a.pk, document_ids=[str(doc.pk)], actor=w.archivist)
    from omni.core.permissions import PermissionDenied
    with pytest.raises(PermissionDenied):
        t.propose(entity_id=w.a.pk, document_ids=[str(doc.pk)], actor=w.nobody)


def test_auto_propose(w, django_capture_on_commit_callbacks):
    set_setting("historical_archives", "transfer_records.auto_propose", True,
                actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    with django_capture_on_commit_callbacks(execute=True):
        kept_document(w, "Délibération A")
    with django_capture_on_commit_callbacks(execute=True):
        kept_document(w, "Délibération B")
    slip = TransferSlip.objects.get(entity=w.a, source="records")
    assert slip.lines.count() == 2 and slip.status == "proposed"


def test_api_inactive_until_configured(w):
    other = world("historical_archives")
    r = other.api.get(f"/api/v1/historical_archives_transfer/candidates?entity={other.a.pk}")
    assert r.json() == {"configured": False, "records": []}
    doc = kept_document(w)
    from omni.vertical_testing import client
    api = client(w.archivist)
    assert api.get(f"/api/v1/historical_archives_transfer/candidates?entity={w.a.pk}").json()["records"][0]["id"] \
        == str(doc.pk)
    r = api.post("/api/v1/historical_archives_transfer/propose",
                 {"entity_id": w.a.pk, "document_ids": [str(doc.pk)], "parent_unit_id": w.fonds.pk}, format="json")
    assert r.status_code == 201 and r.json()["lines"] == 1
