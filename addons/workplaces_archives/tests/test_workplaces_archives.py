"""Add-on 137 → 14: filing a workspace document in the filing plan (AR1–AR4), once, automatic on archiving."""
import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from modules.archives.testing import rule_for

from addons.workplaces_archives import services as a
from addons.workplaces_archives.models import FiledDocument
from modules.archives import permissions as AP
from modules.archives.models import Document as Record
from modules.archives.services import archive as archives
from modules.workplaces import services as s
from modules.workplaces.models import Document, Member, Workplace
from modules.workplaces.workflows import workplace_flow
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UserFactory, holder
from omni.vertical_testing import client, module_perms, world

pytestmark = pytest.mark.django_db


def put(obj, actor, rules):
    created = obj.pk is None
    if created:
        obj.created_by = actor
    obj.updated_by = actor
    rules(obj, created)
    obj.save()
    return obj


@pytest.fixture
def w(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    w = world("workplaces")
    perms = [p for p in module_perms("workplaces") if not p.endswith("view_all")]
    w.alice = holder(PositionFactory(unit=w.unit, title="Alice"), *perms, *AP.ALL)
    w.bob = holder(PositionFactory(unit=w.unit, title="Bob"), *perms, *AP.ALL)
    w.node = archives.save_node(actor=w.alice, entity_id=w.a.pk, code="2.1", title="Projets",
                                retention_rule_id=rule_for(w.a.pk, 5, "keep").id)
    w.space = put(Workplace(entity=w.a, name="Projet Alpha"), w.alice, s.workplace_rules)
    put(Member(entity=w.a, workplace=w.space, user=w.bob, role="contributor"), w.alice, s.member_rules)
    w.doc = put(Document(entity=w.a, workplace=w.space, name="rapport.pdf",
                         file=SimpleUploadedFile("rapport.pdf", b"%PDF-1.4 rapport", content_type="application/pdf")),
                w.alice, s.document_rules)
    return w


def test_file_document_with_checksum_once(w):
    assert list(a.candidates(w.space)) == [w.doc]
    link = a.file(document=w.doc, node_id=w.node.pk, actor=w.alice)
    rec = Record.objects.get(pk=link.record_id)
    assert rec.source_type == "workplaces.document" and rec.source_id == str(w.doc.pk)
    assert rec.versions.get().sha256 == w.doc.sha256 == link.sha256
    assert list(a.candidates(w.space)) == []
    with pytest.raises(ValidationError):
        a.file(document=w.doc, node_id=w.node.pk, actor=w.alice)
    from modules.workplaces.models import Activity
    assert Activity.objects.filter(workplace=w.space, kind="document_filed").exists()


def test_rules(w):
    with pytest.raises(PermissionDenied):                         # AR2: a contributor does not file
        a.file(document=w.doc, node_id=w.node.pk, actor=w.bob)
    s.trash(w.doc, w.alice)
    w.doc.refresh_from_db()
    with pytest.raises(ValidationError):                          # AR3
        a.file(document=w.doc, node_id=w.node.pk, actor=w.alice)


def test_auto_filing_on_archive_and_api(w, django_capture_on_commit_callbacks):
    r = client(w.alice).get(f"/api/v1/workplaces_archives/{w.space.pk}/candidates")
    assert r.status_code == 200 and r.json()["documents"][0]["id"] == w.doc.pk
    set_setting("workplaces", "archives.auto_node", w.node.pk, actor=UserFactory(is_superuser=True),
                target_id=w.a.pk)
    with django_capture_on_commit_callbacks(execute=True):
        workplace_flow.run(w.space, "archive", actor=w.alice)
    assert FiledDocument.objects.filter(workplace_document=w.doc).exists()
