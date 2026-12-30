"""Add-on office_workplaces: rights of the space (RG01), one live copy (RG02), a new version sent back (RG03)."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from addons.office_workplaces import services as ow
from modules.ai_assistant.module_tools.office import office_find_documents, office_read_document
from modules.office import services as office
from modules.office.kinds import KINDS
from modules.office.models import Document as Page
from modules.workplaces import services as spaces
from modules.workplaces.models import Document, Member, NodePermission, Workplace
from omni.core.permissions import PermissionDenied
from omni.testing import PositionFactory, UnitFactory, holder
from omni.vertical import BusinessRuleError
from omni.vertical_testing import client, module_perms, world

pytestmark = pytest.mark.django_db
MODULES = ("office", "office_word", "workplaces", "office_workplaces")


@pytest.fixture
def w():
    w = world(*MODULES)
    w.unit = UnitFactory(entity=w.a)
    w.lea, w.paul, w.out = (_person(w) for _ in range(3))
    w.wp = Workplace.objects.create(entity=w.a, name="Projet", created_by=w.manager, updated_by=w.manager,
                                    owner=w.manager)
    for user, role in ((w.manager, "owner"), (w.lea, "contributor"), (w.paul, "viewer")):
        Member.objects.update_or_create(entity=w.a, workplace=w.wp, user=user, defaults={"role": role})
    w.doc = _file(w, "Rapport.docx", _docx("Bonjour"))
    return w


def _person(w):
    return holder(PositionFactory(unit=w.unit), *module_perms("office"), "workplaces.view_document",
                  "workplaces.add_document", "workplaces.change_document")


def _docx(text):
    kind = KINDS["word"]
    return kind.exporter("docx").dump(kind.from_markdown(text), None, "T")


def _file(w, name, data):
    d = Document(entity=w.a, workplace=w.wp, name=name, file=SimpleUploadedFile(name, data), created_by=w.manager,
                 updated_by=w.manager)
    spaces.document_rules(d, True)
    d.save()
    return d


def _open(w, user):
    return Page.objects.get(pk=int(ow.edit_online(w.doc, user)["open"].rsplit("/", 1)[1]))


def test_rg01_the_space_decides_who_reads_and_writes(w):
    page = _open(w, w.lea)
    assert [ow.level(page, u) for u in (w.manager, w.lea, w.paul, w.out)] == ["edit", "edit", "view", ""]
    with pytest.raises(PermissionDenied):
        ow.edit_online(w.doc, w.out)
    # Restricted document: seen by its grantees only.
    grant = NodePermission.objects.create(entity=w.a, workplace=w.wp, document=w.doc,
                                          member=spaces.member_of(w.wp, w.lea))
    Document.objects.filter(pk=w.doc.pk).update(restricted=True)
    assert [ow.level(page, u) for u in (w.manager, w.lea, w.paul)] == ["edit", "view", ""]
    grant.can_edit = True
    grant.save()
    assert ow.level(page, w.lea) == "edit"
    # Someone holds the document in the space: read only for the others.
    Document.objects.filter(pk=w.doc.pk).update(locked_by=w.manager)
    assert ow.level(page, w.lea) == "view" and ow.level(page, w.manager) == "edit"


def test_rg02_one_live_copy_for_everyone(w):
    assert _open(w, w.lea) == _open(w, w.manager) and Page.objects.count() == 1
    page = Page.objects.get()
    assert (page.kind, page.name, page.text) == ("word", "Rapport", "Bonjour")
    assert not office.visible_documents(w.lea).exists()          # it stays in the space, not in a personal folder
    w.doc = _file(w, "photo.zip", b"PK")
    with pytest.raises(BusinessRuleError) as e:
        ow.edit_online(w.doc, w.lea)
    assert e.value.rule == "RG02"


def test_rg03_the_content_goes_back_as_a_new_version(w):
    page = _open(w, w.lea)
    office.write_markdown(page, w.lea, {"markdown": "Au revoir"})
    r = client(w.lea).post(f"/api/v1/office/doc/{page.pk}/do/publish", content_type="application/json")
    assert r.status_code == 200, r.content
    new = Document.objects.get(workplace=w.wp, is_current=True)
    assert (new.version, new.previous_id, new.name, new.created_by) == (2, w.doc.pk, "Rapport.docx", w.lea)
    assert client(w.lea).get(f"/api/v1/office/doc/{page.pk}").json()["origin"]["href"].endswith(f"/{new.pk}")
    assert ow.edit_online(new, w.lea)["open"] == f"/office/{page.pk}"
    with pytest.raises(PermissionDenied):
        office.publish(page, w.paul)


def test_the_live_copy_goes_with_the_document(w):
    _open(w, w.lea)
    w.doc.delete()
    assert not Page.objects.exists()


def test_the_action_is_on_the_screen_of_the_space(w):
    r = client(w.lea).post(f"/api/v1/workplaces/documents/{w.doc.pk}/edit-online", content_type="application/json")
    assert r.status_code == 200 and r.json()["result"]["open"].startswith("/office/"), r.content


def test_the_assistant_reads_only_what_the_user_may_open(w):
    mine = office.create(actor=w.lea, entity_id=w.a.pk, name="Budget 2027", kind="word")
    office.write_markdown(mine, w.lea, {"markdown": "Achat de deux camions"})
    assert [d["name"] for d in office_find_documents(user=w.lea, entity_id=w.a.pk, query="camions")["documents"]] == [
        "Budget 2027"]
    assert "camions" in office_read_document(user=w.lea, entity_id=w.a.pk, document_id=mine.pk)["text"]
    assert not office_find_documents(user=w.paul, entity_id=w.a.pk, query="camions")["documents"]
    assert "error" in office_read_document(user=w.paul, entity_id=w.a.pk, document_id=mine.pk)
