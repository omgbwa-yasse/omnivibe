"""Add-on office_archives: rights (RG01), files made (RG02), one record per document (RG03)."""
import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from addons.office_archives import services as a
from addons.office_archives.models import ArchivedCopy
from modules.archives import permissions as AP
from modules.archives.models import Document as Record
from modules.archives.services import archive as archives
from modules.archives.storage import for_version
from modules.archives.testing import rule_for
from modules.office import services as office
from modules.office.kinds import KINDS
from modules.office.models import Document, Folder
from omni.core.permissions import PermissionDenied
from omni.testing import PositionFactory, holder
from omni.vertical import BusinessRuleError
from omni.vertical_testing import client, module_perms, world

pytestmark = pytest.mark.django_db
MODULES = ("office", "office_word", "office_sheets", "office_slides", "office_notes", "archives", "office_archives")
URL = "/api/v1/office/archive"


@pytest.fixture
def w(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    w = world(*MODULES)
    perms = module_perms("office")
    w.lea = holder(PositionFactory(unit=w.unit, title="Léa"), *perms, *AP.ALL)
    w.paul = holder(PositionFactory(unit=w.unit, title="Paul"), *perms)
    w.node = archives.save_node(actor=w.lea, entity_id=w.a.pk, code="1.2", title="Rapports",
                                retention_rule_id=rule_for(w.a.pk, 5, "keep").id)
    return w


def page(w, kind="word", md="Bonjour **à tous**", name="Rapport", **kw):
    content = KINDS[kind].from_markdown(md)
    return office.create(actor=w.lea, entity_id=w.a.pk, name=name, kind=kind, content=content, **kw)


def read_version(v):
    return b"".join(for_version(v).open(v.storage_ref))


def versions(link):
    return list(Record.objects.get(pk=link.record_id).versions.order_by("number"))


@pytest.mark.parametrize("kind", ["word", "note", "sheet", "slides"])
def test_rg02_each_editor_is_filed_as_pdfa(w, kind):
    link, lost = a.file(page(w, kind, "# Titre\n\nTexte"), w.lea, node_id=w.node.pk)
    (v,) = versions(link)
    assert v.mime_type == "application/pdf" and not lost
    assert b"pdfaid:part" in read_version(v)


def test_rg02_tiff_and_editable_copy(w):
    link, _lost = a.file(page(w, "slides", "# Un\n\n# Deux"), w.lea, node_id=w.node.pk, fmt="tiff", keep_source=True)
    source, picture = versions(link)
    assert source.filename.endswith(".pptx") and picture.filename.endswith(".tif")
    with Image.open(io.BytesIO(read_version(picture))) as img:
        assert img.format == "TIFF" and img.info["dpi"][0] == 300


def test_rg03_one_record_new_version_only_after_a_change(w):
    d = page(w)
    first, _ = a.file(d, w.lea, node_id=w.node.pk)
    with pytest.raises(BusinessRuleError) as e:
        a.file(d, w.lea, node_id=w.node.pk)
    assert e.value.rule == "RG03"
    d.content = KINDS["word"].from_markdown("Une suite")
    d.save()
    again, _ = a.file(d, w.lea, node_id=w.node.pk)
    assert again.record_id == first.record_id and len(versions(again)) == 2
    assert Record.objects.get(pk=first.record_id).source_id == str(d.pk)
    Record.objects.filter(pk=first.record_id).update(status="closed")
    d.content = KINDS["word"].from_markdown("Encore")
    d.save()
    assert a.file(d, w.lea, node_id=w.node.pk)[0].record_id != first.record_id
    assert ArchivedCopy.objects.count() == 1


def test_rg01_rights(w):
    d = page(w)
    with pytest.raises(PermissionDenied):
        a.file(d, w.paul, node_id=w.node.pk)
    office.share(actor=w.lea, document=d, user_id=w.paul.pk, level="edit")
    with pytest.raises(PermissionDenied):                          # may write, may not file in the archives
        a.file(d, w.paul, node_id=w.node.pk)
    assert client(w.paul).get(f"{URL}?entity={w.a.pk}").status_code == 403


def test_folder_and_cards_through_the_api(w):
    top = Folder.objects.create(entity=w.a, name="Dossier", owner=w.lea, created_by=w.lea)
    below = Folder.objects.create(entity=w.a, name="Sous", owner=w.lea, parent=top, created_by=w.lea)
    one, _two = page(w, folder=top, name="A"), page(w, "sheet", "| a |\n|---|\n| 1 |", folder=below, name="B")
    office.receive(actor=w.lea, entity_id=w.a.pk, folder=top,
                   file=SimpleUploadedFile("son.mp3", b"ID3\x03" + b"0" * 60))
    api = client(w.lea)
    got = api.get(f"{URL}?entity={w.a.pk}").json()
    assert got["ready"] and got["nodes"][0]["id"] == w.node.pk and got["format"] == "pdfa"
    r = api.post(f"{URL}?entity={w.a.pk}", {"folder_id": top.pk, "node_id": w.node.pk, "format": "pdfa"},
                 format="json")
    assert [x["ok"] for x in r.json()["results"]] == [True, True, False], r.content
    home = api.get(f"/api/v1/office/home?entity={w.a.pk}&folder={top.pk}").json()
    mine = next(d for d in home["documents"] if d["id"] == one.pk)
    assert "archive" in home["extras"] and mine["extras"]["archive"]["href"].startswith("/archives/")
    detail = api.get(f"/api/v1/office/doc/{one.pk}").json()
    assert detail["offers"] == ["archive"] and detail["extras"]["archive"]["format"] == "pdfa"
    assert Document.objects.get(pk=one.pk).trashed_at is None
