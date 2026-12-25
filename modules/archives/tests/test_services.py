"""Services: filing plan, checklist, filing, versions, closing, final action, file checks, transitions."""
from __future__ import annotations
from modules.archives.testing import rule_for

import datetime as dt
import hashlib
import os

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from modules.archives.models import Document, FilingNode
from modules.archives.selectors import checklist
from modules.archives.services import archive as svc
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

from .conftest import PDF, PNG, pdf

S = Document.Status


def _age(doc: Document, years: int = 6) -> Document:
    """Pretend the document was closed long ago (its final action is due)."""
    Document.objects.filter(pk=doc.pk).update(disposal_due_on=timezone.localdate() - dt.timedelta(days=1))
    return Document.objects.get(pk=doc.pk)


# ── A01 / A02 ─────────────────────────────────────────────────────────────────────────────
def test_a01_filing_plan_code_unique_and_parent_same_entity(records):
    with pytest.raises(ValidationError):
        svc.save_node(actor=records.archivist, entity_id=records.hall.id, code="1.2", title="Doublon")
    other_node = svc.save_node(actor=records.outsider, entity_id=records.other.id, code="9", title="Yaoundé",
                               retention_rule_id=rule_for(records.other.id, 1, "destroy").id)
    with pytest.raises(ValidationError) as e:
        svc.save_node(actor=records.archivist, entity_id=records.hall.id, code="3", title="X", parent_id=other_node.id)
    assert "parent" in e.value.message_dict


def test_a01_only_archivist_manages_the_plan(records):
    with pytest.raises(PermissionDenied):
        svc.save_node(actor=records.agent, entity_id=records.hall.id, code="4", title="Intrus")


def test_a02_checklist(db, records):
    state = checklist(records.hall.id).as_dict()
    assert {k: state[k] for k in ("filing_plan", "retention_rules", "storage_space", "complete")} == {
        "filing_plan": True, "retention_rules": True, "storage_space": True, "complete": True}
    assert (state["storage_provider"], state["antivirus"]) == ("local", None)  # no antivirus add-on loaded
    # The link heading → rule is optional: a heading without a rule does not block the configuration.
    svc.save_node(actor=records.archivist, entity_id=records.hall.id, code="5", title="Sans règle")
    assert checklist(records.hall.id).retention_rules is True
    # An empty retention schedule does.
    from modules.archives.models import RetentionRule
    RetentionRule.objects.filter(entity_id=records.hall.id).update(is_active=False)
    assert checklist(records.hall.id).retention_rules is False
    assert checklist(records.other.id).filing_plan is False


def test_a03_filing_refused_until_configured(records):
    from modules.archives.models import RetentionRule
    RetentionRule.objects.filter(entity_id=records.hall.id).update(is_active=False)
    with pytest.raises(ValidationError) as e:
        records.file()
    assert "configured" in str(e.value) or "configur" in str(e.value)


# ── A03 / A04 / file checks ───────────────────────────────────────────────────────────────
def test_a03_file_stores_file_and_checksum(records):
    doc = records.file()
    v = doc.versions.get()
    assert (doc.status, v.number, v.mime_type, v.size) == (S.ACTIVE, 1, "application/pdf", len(PDF))
    assert v.sha256 == hashlib.sha256(PDF).hexdigest()
    from modules.archives import storage
    assert b"".join(storage.for_version(v).open(v.storage_ref)) == PDF
    assert v.provider == "local" and "lettre" not in v.storage_ref  # opaque storage path


@pytest.mark.parametrize("name,content", [
    ("virus.pdf", b"MZ\x90\x00 not a pdf"),          # executable renamed .pdf
    ("archive.zip", b"PK\x03\x04 plain zip"),         # zip that is not an office document
    ("vide.pdf", b""),
])
def test_a03_rejected_files(records, name, content):
    with pytest.raises(ValidationError) as e:
        records.file(upload=SimpleUploadedFile(name, content))
    assert "file" in e.value.message_dict
    assert Document.objects.count() == 0


def test_a03_size_limit(records, settings):
    settings.OMNI_MAX_UPLOAD_MB = 0
    with pytest.raises(ValidationError):
        records.file()


def test_a03_accepted_types(records):
    records.file(upload=SimpleUploadedFile("scan.png", PNG))
    records.file(upload=SimpleUploadedFile("notes.txt", "Compte rendu de la réunion".encode()))
    records.file(upload=SimpleUploadedFile("budget.xlsx", b"PK\x03\x04" + b"\x00" * 20))
    assert Document.objects.count() == 3


def test_a04_new_version_keeps_previous(records):
    doc = records.file()
    v2 = svc.add_version(document=doc, actor=records.agent, upload=pdf("lettre-v2.pdf", PDF + b"% v2"))
    assert v2.number == 2 and doc.versions.count() == 2


def test_a05_update_record(records):
    doc = svc.update_document(document=records.file(), actor=records.agent,
                              changes={"title": "Lettre du MINDDEVEL", "node_id": records.admin_node.id})
    assert (doc.title, doc.node) == ("Lettre du MINDDEVEL", records.admin_node)


# ── A06 / A09 / A10 ───────────────────────────────────────────────────────────────────────
def test_a06_close_computes_due_date(records):
    doc = svc.close_document(document=records.file(), actor=records.agent)
    today = timezone.localdate()
    assert doc.status == S.CLOSED and doc.disposal_due_on == today.replace(year=today.year + 5)


def test_a09_destroy_erases_files_and_keeps_record(records, django_capture_on_commit_callbacks):
    doc = records.file()
    from django.conf import settings
    path = os.path.join(settings.MEDIA_ROOT, doc.versions.get().storage_ref)
    assert os.path.exists(path)
    doc = _age(svc.close_document(document=doc, actor=records.agent))
    with django_capture_on_commit_callbacks(execute=True):
        doc = svc.destroy_document(document=doc, actor=records.archivist, reason="Bordereau n° 12/2031")
    v = doc.versions.get()
    assert doc.status == S.DESTROYED and not v.storage_ref and not os.path.exists(path)
    assert v.sha256 == hashlib.sha256(PDF).hexdigest()  # proof kept


def test_a09_destroy_requires_reason_due_date_and_rule(records):
    doc = svc.close_document(document=records.file(), actor=records.agent)
    with pytest.raises(InvalidTransition):
        svc.destroy_document(document=doc, actor=records.archivist, reason="trop tôt")  # not due yet
    doc = _age(doc)
    with pytest.raises(ValidationError):
        svc.destroy_document(document=doc, actor=records.archivist, reason=" ")
    kept = _age(svc.close_document(document=records.file(node=records.council), actor=records.agent))
    with pytest.raises(InvalidTransition):
        svc.destroy_document(document=kept, actor=records.archivist, reason="x")  # rule says keep


def test_a10_keep_and_review_rule(records):
    council = _age(svc.close_document(document=records.file(node=records.council), actor=records.agent))
    assert svc.keep_document(document=council, actor=records.archivist).status == S.KEPT
    review = _age(svc.close_document(document=records.file(node=records.admin_node), actor=records.agent))
    assert svc.keep_document(document=review, actor=records.archivist).status == S.KEPT  # review allows both


def test_dispose_needs_right(records):
    doc = _age(svc.close_document(document=records.file(), actor=records.agent))
    with pytest.raises(PermissionDenied):
        svc.destroy_document(document=doc, actor=records.agent, reason="x")


# ── Forbidden transitions ─────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("state", [S.CLOSED, S.DESTROYED, S.KEPT])
@pytest.mark.parametrize("action", ["update", "add_version", "close"])
def test_forbidden_on_non_active(records, state, action):
    doc = svc.close_document(document=records.file(node=records.admin_node), actor=records.agent)
    if state != S.CLOSED:
        doc = _age(doc)
        doc = (svc.destroy_document(document=doc, actor=records.archivist, reason="x") if state == S.DESTROYED
               else svc.keep_document(document=doc, actor=records.archivist))
    run = {
        "update": lambda: svc.update_document(document=doc, actor=records.agent, changes={"title": "x"}),
        "add_version": lambda: svc.add_version(document=doc, actor=records.agent, upload=pdf()),
        "close": lambda: svc.close_document(document=doc, actor=records.agent),
    }[action]
    with pytest.raises(InvalidTransition):
        run()


@pytest.mark.parametrize("action", ["destroy", "keep"])
def test_forbidden_final_action_on_active(records, action):
    doc = records.file(node=records.admin_node)
    with pytest.raises(InvalidTransition):
        if action == "destroy":
            svc.destroy_document(document=doc, actor=records.archivist, reason="x")
        else:
            svc.keep_document(document=doc, actor=records.archivist)


def test_heading_with_documents_cannot_be_deleted(records):
    records.file()
    from django.db.models import ProtectedError
    with pytest.raises(ProtectedError):
        FilingNode.objects.filter(pk=records.mail_node.pk).delete()


def test_schedule_apart_from_plan_inheritance_and_frozen_rule(records):
    """A sub-heading without a rule follows its parent's; the rule applied is kept on the closed document."""
    rule = svc.save_rule(actor=records.archivist, entity_id=records.hall.id, code="R07-DES", title="Pièces",
                         retention_years=7, final_action="destroy", legal_reference="Loi n° 2000/010, art. 12")
    parent = svc.save_node(actor=records.archivist, entity_id=records.hall.id, code="8", title="Dossiers",
                           retention_rule_id=rule.id)
    child = svc.save_node(actor=records.archivist, entity_id=records.hall.id, code="8.1", title="Sous-dossiers",
                          parent_id=parent.id)
    assert child.retention_rule_id is None and child.effective_rule == rule and child.inherited_rule
    doc = records.file(node=child)
    doc = svc.close_document(document=doc, actor=records.archivist)
    assert doc.retention_rule == rule
    assert doc.disposal_due_on.year == doc.closed_at.year + 7
    rule = svc.save_rule(actor=records.archivist, entity_id=records.hall.id, rule=rule, retention_years=30)
    doc.refresh_from_db()
    assert doc.retention_rule.retention_years == 30  # the link stays; the due date already computed does not move
    other = svc.save_node(actor=records.archivist, entity_id=records.hall.id, code="9", title="Sans règle")
    with pytest.raises(ValidationError):
        svc.close_document(document=records.file(node=other), actor=records.archivist)
