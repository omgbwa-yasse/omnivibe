"""Module 147 Office: one test per rule (RG01–RG16) and the main acceptance criteria."""
import base64
import datetime as dt

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from modules.office import convert
from modules.office import richtext as rt
from modules.office import services as s
from modules.office.models import Comment, Document, Folder, Share, ShareLink, Update, Version
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UserFactory, holder
from omni.vertical import BusinessRuleError
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, client, module_perms, world

M = "office"
A = "/api/v1/office"
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJ"
                       "AAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
pytestmark = pytest.mark.django_db


@pytest.fixture
def w():
    w = world(M, "office_notes")
    perms = [p for p in module_perms(M) if p not in ("office.admin", "office.transfer_document")]
    for name in ("alice", "bob", "carol"):
        u = holder(PositionFactory(unit=w.unit, title=name), *perms)
        type(u).objects.filter(pk=u.pk).update(username=name)
        u.refresh_from_db()
        setattr(w, name, u)
        setattr(w, f"{name}_api", client(u))
    return w


def setp(w, key, value):
    set_setting(M, key, value, actor=UserFactory(is_superuser=True), target_id=w.a.pk)


def note(w, by=None, name="Note", md="Bonjour", **kw):
    return s.create(actor=by or w.alice, entity_id=w.a.pk, name=name, kind="note", content=rt.from_markdown(md), **kw)


def refuse(rule):
    return pytest.raises(BusinessRuleError, match=rf"\[{rule}\]")


def b64(b):
    return base64.b64encode(b).decode()


def test_contract_and_defaults(w):
    assert_contract(M)
    assert_defaults_idempotent(M, w.a)
    from addons.office_notes.defaults import install
    assert install(w.a) == 0


# ── Rights ────────────────────────────────────────────────────────────────────────────────────
def test_rg01_a_document_is_personal(w):
    d = note(w)
    admin = client(holder(PositionFactory(unit=w.unit, title="Admin"), *module_perms(M)))
    for api in (w.bob_api, admin):
        assert api.get(f"{A}/doc/{d.pk}").status_code == 403
        assert api.get(f"{A}/documents/{d.pk}").status_code == 404
        for action in ("archive", "trash", "read-text", "duplicate"):
            assert api.post(f"{A}/documents/{d.pk}/{action}", {}, format="json").status_code == 404
        assert api.get(f"{A}/documents").json()["total"] == 0
    assert w.alice_api.get(f"{A}/doc/{d.pk}").json()["level"] == "owner"


def test_rg02_share_levels_and_highest_wins(w):
    d = note(w)
    s.share(actor=w.alice, document=d, user_id=w.bob.pk, level="view")
    assert s.rank(d, w.bob) == 1
    s.share(actor=w.alice, document=d, unit_id=w.unit.pk, level="comment")
    assert s.rank(d, w.bob) == s.rank(d, w.carol) == 2
    s.share(actor=w.alice, document=d, everyone=True, level="edit")
    assert s.rank(d, w.bob) == 3
    with pytest.raises(PermissionDenied):
        s.share(actor=w.bob, document=d, user_id=w.carol.pk, level="edit")


def test_rg02_folder_share_reaches_below(w):
    top = Folder.objects.create(entity=w.a, owner=w.alice, name="Haut")
    sub = Folder.objects.create(entity=w.a, owner=w.alice, name="Bas", parent=top)
    d = note(w, folder=sub)
    assert s.rank(d, w.bob) == 0
    x = s.share(actor=w.alice, folder=top, user_id=w.bob.pk, level="edit")
    assert s.rank(d, w.bob) == 3
    r = w.bob_api.get(f"{A}/home?view=shared&entity={w.a.pk}").json()
    assert [f["name"] for f in r["folders"]] == ["Haut"]
    r = w.bob_api.get(f"{A}/home?folder={sub.pk}&entity={w.a.pk}").json()
    assert [f["name"] for f in r["trail"]] == ["Haut", "Bas"] and r["documents"][0]["id"] == d.pk and r["can_add"]
    mine = note(w, by=w.bob, folder=sub)
    assert mine.owner_id == w.alice.pk
    x.until = timezone.localdate() - dt.timedelta(days=1)
    x.save()
    assert s.rank(d, w.bob) == 0


def test_rg03_the_position_right_is_needed_too(w):
    d = note(w)
    reader = holder(PositionFactory(unit=w.unit, title="Lecteur"), "office.view_document")
    s.share(actor=w.alice, document=d, user_id=reader.pk, level="edit")
    api = client(reader)
    assert api.get(f"{A}/doc/{d.pk}").json()["level"] == "comment"
    assert api.patch(f"{A}/doc/{d.pk}", {"name": "x"}, format="json").status_code == 403


# ── Files, folders, trash ─────────────────────────────────────────────────────────────────────
def test_rg04_size_and_quota(w):
    setp(w, "max_file_mb", 1)
    big = SimpleUploadedFile("a.bin", b"0" * (1024 * 1024 + 1))
    with refuse("RG04"):
        s.receive(actor=w.alice, entity_id=w.a.pk, file=big)
    setp(w, "quota_mb", 10)
    d = s.receive(actor=w.alice, entity_id=w.a.pk, file=SimpleUploadedFile("a.bin", b"ok"))
    Document.objects.filter(pk=d.pk).update(size=10 * 1024 * 1024)
    with refuse("RG04"):
        s.receive(actor=w.alice, entity_id=w.a.pk, file=SimpleUploadedFile("b.bin", b"ok"))


def test_f02_upload_keeps_the_original_and_opens_it(w):
    f = SimpleUploadedFile("Idées.md", "# Été\n\n- un".encode())
    r = w.alice_api.post(f"{A}/upload?entity={w.a.pk}", {"file": f})
    assert r.status_code == 200, r.content
    d = Document.objects.get(pk=r.json()["id"])
    assert (d.kind, d.name) == ("note", "Idées") and "Été" in d.text
    r = w.alice_api.get(f"{A}/doc/{d.pk}/original")
    assert r.content == "# Été\n\n- un".encode() and "attachment" in r["Content-Disposition"]
    assert d.versions.get().reason == "import"
    out = w.alice_api.get(f"{A}/doc/{d.pk}/export/md").content.decode()
    assert "# Été" in out and "- un" in out


def test_rg05_folders_and_moves(w):
    a = w.alice_api.post(f"{A}/folder?entity={w.a.pk}", {"name": "A"}, format="json").json()
    b = w.alice_api.post(f"{A}/folder?entity={w.a.pk}", {"name": "B", "parent_id": a["id"]}, format="json").json()
    r = w.alice_api.patch(f"{A}/folder/{a['id']}", {"parent_id": b["id"]}, format="json")
    assert r.status_code == 422 and "RG05" in str(r.json())
    d = note(w)
    assert w.alice_api.patch(f"{A}/doc/{d.pk}", {"folder_id": b["id"]}, format="json").json()["folder_id"] == b["id"]
    s.share(actor=w.alice, document=d, user_id=w.bob.pk, level="edit")
    assert w.bob_api.patch(f"{A}/doc/{d.pk}", {"folder_id": None}, format="json").status_code == 422
    assert w.bob_api.patch(f"{A}/doc/{d.pk}", {"name": "Neuf"}, format="json").json()["name"] == "Neuf"


def test_rg06_unknown_editor_and_bad_content(w):
    with refuse("RG06"):
        s.create(actor=w.alice, entity_id=w.a.pk, name="x", kind="zzz")
    with refuse("RG06"):
        s.create(actor=w.alice, entity_id=w.a.pk, name="x", kind="note", content={"type": "nope"})
    w.a.enabled_modules = ["office"]
    w.a.save()
    d = Document.objects.create(entity=w.a, owner=w.alice, name="n", kind="note", content=rt.blank())
    r = w.alice_api.get(f"{A}/doc/{d.pk}").json()
    assert r["editor"] is False and r["content"] is None


def test_rg07_only_pictures_and_never_active_files_inline(w):
    d = note(w)
    r = w.alice_api.post(f"{A}/doc/{d.pk}/assets", {"file": SimpleUploadedFile("a.png", PNG, "image/png")})
    src = r.json()["src"]
    assert src.startswith(f"/office/files/{d.pk}/assets/")
    aid = src.rsplit("/", 1)[1]
    assert w.alice_api.get(f"{A}/doc/{d.pk}/assets/{aid}").content == PNG
    assert w.bob_api.get(f"{A}/doc/{d.pk}/assets/{aid}").status_code == 403
    r = w.alice_api.post(f"{A}/doc/{d.pk}/assets", {"file": SimpleUploadedFile("a.png", b"<svg/>", "image/png")})
    assert r.status_code == 422
    h = s.receive(actor=w.alice, entity_id=w.a.pk, file=SimpleUploadedFile("p.html", b"<script>1</script>"))
    r = w.alice_api.get(f"{A}/doc/{h.pk}/original?inline=1")
    assert r["Content-Type"] == "application/octet-stream" and "attachment" in r["Content-Disposition"]


def test_rg08_trash_and_purge(w, django_capture_on_commit_callbacks):
    d = s.receive(actor=w.alice, entity_id=w.a.pk, file=SimpleUploadedFile("a.txtx", b"ok"))
    s.share(actor=w.alice, document=d, user_id=w.bob.pk, level="edit")
    with pytest.raises(PermissionDenied):
        s.trash(d, w.bob)
    with refuse("RG08"):
        s.purge(d, w.alice)
    s.trash(d, w.alice)
    assert w.bob_api.get(f"{A}/doc/{d.pk}").status_code in (403, 422)
    assert w.alice_api.get(f"{A}/home?view=trash&entity={w.a.pk}").json()["total"] == 1
    s.take_out(d, w.alice)
    s.trash(d, w.alice)
    assert s.daily(w.a.pk)["purged"] == 0
    Document.objects.filter(pk=d.pk).update(trashed_at=timezone.now() - dt.timedelta(days=31))
    with django_capture_on_commit_callbacks(execute=True):
        assert s.daily(w.a.pk)["purged"] == 1
    assert not Document.objects.filter(pk=d.pk).exists()


def test_rg08_removing_a_folder_sends_its_documents_to_the_trash(w):
    top = Folder.objects.create(entity=w.a, owner=w.alice, name="Haut")
    d = note(w, folder=Folder.objects.create(entity=w.a, owner=w.alice, name="Bas", parent=top))
    assert w.alice_api.delete(f"{A}/folder/{top.pk}").json() == {"documents": 1, "folders": 2}
    d.refresh_from_db()
    assert d.trashed_at and d.folder_id is None


def test_f04_duplicate_is_personal(w):
    d = note(w, tags=["b", "a", "a"])
    s.share(actor=w.alice, document=d, user_id=w.bob.pk, level="view")
    a = s.add_asset(d, PNG, "image/png", "p", w.alice)
    d.content["content"].append({"type": "image", "attrs": {"src": s.asset_src(a)}})
    d.save()
    c = s.duplicate(d, w.bob)
    assert c.owner_id == w.bob.pk and not c.shares.exists() and c.tags == ["a", "b"]
    assert c.content["content"][-1]["attrs"]["src"] == s.asset_src(c.assets.get())


# ── Sharing ───────────────────────────────────────────────────────────────────────────────────
def test_rg10_beneficiaries(w):
    d = note(w)
    for kw in ({}, {"user_id": w.bob.pk, "everyone": True}, {"user_id": w.alice.pk}, {"user_id": UserFactory().pk}):
        with refuse("RG10"):
            s.share(actor=w.alice, document=d, **kw)
    s.share(actor=w.alice, document=d, user_id=w.bob.pk)
    s.share(actor=w.alice, document=d, user_id=w.bob.pk, level="edit")
    x = Share.objects.get()
    assert x.level == "edit"
    assert w.carol_api.delete(f"{A}/share/{x.pk}").status_code == 403
    assert w.bob_api.delete(f"{A}/share/{x.pk}").status_code == 200


def test_rg11_links(w):
    from rest_framework.test import APIClient
    d = note(w, md="Secret")
    with refuse("RG11"):
        s.make_link(d, w.alice, {"days": 31})
    link = s.make_link(d, w.alice, {"days": 3, "level": "edit", "can_download": False})
    assert link["token"] not in str(ShareLink.objects.values().get())
    url = f"{A}/public/{link['token']}"
    anon = APIClient()
    r = anon.get(url)
    assert r.json()["text"] == "" and "Secret" in str(r.json()["content"]) and r.json()["exports"] == []
    assert anon.get(f"{url}/file/md").status_code == 422
    assert w.bob_api.get(url).json() == {"document_id": d.pk} and s.rank(d, w.bob) == 3
    setp(w, "anonymous_links", False)
    assert anon.get(url).status_code == 422
    setp(w, "anonymous_links", True)
    s.revoke_link(ShareLink.objects.get(), w.alice)
    assert anon.get(url).status_code == 422


# ── Live edition ──────────────────────────────────────────────────────────────────────────────
def test_rg11_links_need_their_own_right(w):
    perms = [p for p in module_perms(M) if p not in ("office.admin", "office.transfer_document")
             and not p.endswith("_sharelink")]
    dan = holder(PositionFactory(unit=w.unit, title="dan"), *perms)
    d = note(w, by=dan)
    assert s.share(actor=dan, document=d, user_id=w.bob.pk).pk
    with pytest.raises(PermissionDenied):
        s.make_link(d, dan, {"days": 3})
    assert client(dan).get(f"{A}/doc/{d.pk}").json()["links_enabled"] is False
    assert client(dan).get(f"{A}/home?entity={w.a.pk}").json()["can_link"] is False
    assert w.alice_api.get(f"{A}/home?entity={w.a.pk}").json()["can_link"] is True


def test_rg12_seed_once_then_exchange(w):
    d = note(w)
    s.share(actor=w.alice, document=d, user_id=w.bob.pk, level="edit")
    s.share(actor=w.alice, document=d, user_id=w.carol.pk, level="view")
    url = f"{A}/doc/{d.pk}"

    def post(api, what, **data):
        return api.post(f"{url}/{what}", {"epoch": 1, "client": api.name, **data}, format="json")
    w.alice_api.name, w.bob_api.name, w.carol_api.name = "a", "b", "c"
    assert post(w.alice_api, "seed", state=b64(b"S")).json()["seeded"] is True
    assert post(w.bob_api, "seed", state=b64(b"T")).json()["seeded"] is False
    r = post(w.bob_api, "sync", since=0, updates=[b64(b"1")], presence="x").json()
    assert r["accepted"] and [u[1] for u in r["updates"]] == [b64(b"S"), b64(b"1")] and r["seq"] == 2
    r = post(w.alice_api, "sync", since=1).json()
    assert [u[0] for u in r["updates"]] == [2] and r["peers"][0]["username"] == "bob"
    assert post(w.carol_api, "sync", since=0, updates=[b64(b"9")]).status_code == 403
    assert len(post(w.carol_api, "sync", since=0).json()["updates"]) == 2
    # snapshot folds the updates; an older one is refused
    content = rt.from_markdown("Nouveau texte")
    assert post(w.alice_api, "snapshot", upto=2, content=content, state=b64(b"M")).json()["saved"]
    assert not post(w.bob_api, "snapshot", upto=1, content=content, state=b64(b"M")).json()["saved"]
    d.refresh_from_db()
    assert d.text == "Nouveau texte" and Update.objects.filter(document=d).count() == 1
    assert post(w.carol_api, "sync", since=0).json()["updates"] == [[2, b64(b"M")]]
    post(w.bob_api, "sync", leave=True)
    assert "bob" not in str(post(w.alice_api, "sync", since=2).json()["peers"])


def test_rg13_rg14_versions_restore_and_compare(w):
    d = note(w, md="Ligne une\n\nLigne deux")
    v1 = s.name_version(d, w.alice, {"label": "Première"})
    s.seed_live(d, w.alice, epoch=1, client="a", state=b"S")
    assert s.save_live(d, w.alice, epoch=1, upto=1, content=rt.from_markdown("Ligne une\n\nLigne trois"), state=b"M")
    d.refresh_from_db()
    assert d.versions.count() == 1                       # RG14: less than P04 minutes since the last one
    r = w.alice_api.get(f"{A}/doc/{d.pk}/versions/{v1.number}").json()
    assert {"op": "del", "text": "Ligne deux"} in r["changes"] and {"op": "add", "text": "Ligne trois"} in r["changes"]
    assert w.alice_api.post(f"{A}/doc/{d.pk}/versions/{v1.number}", {}, format="json").json() == {"epoch": 2}
    d.refresh_from_db()
    assert "deux" in d.text and not d.seeded and not d.updates.exists()
    assert [v.reason for v in d.versions.all()] == ["restore", "auto", "named"]
    assert not s.push(d, w.alice, epoch=1, client="a", blobs=[b"old"])


def test_rg14_old_automatic_versions_are_dropped(w):
    setp(w, "max_auto_versions", 5)
    d = note(w)
    s.name_version(d, w.alice, {"label": "gardée"})
    for i in range(9):
        d.content = rt.from_markdown(f"n{i}")
        s.add_version(d, w.alice, "auto")
    assert d.versions.filter(reason="auto").count() == 5 and d.versions.filter(reason="named").count() == 1
    assert Version.objects.filter(document=d).first().number == 10


def test_rg15_comments_mentions_and_suggestions(w):
    d = note(w)
    s.share(actor=w.alice, document=d, user_id=w.bob.pk, level="comment")
    url = f"{A}/doc/{d.pk}/comments"
    c = w.bob_api.post(url, {"body": "Vu @alice @carol", "quote": "Bonjour"}, format="json").json()
    w.alice_api.post(url, {"body": "Merci", "parent_id": c["id"]}, format="json")
    assert w.carol_api.post(url, {"body": "x"}, format="json").status_code == 403
    assert w.bob_api.post(url, {"body": " "}, format="json").status_code == 422
    g = w.bob_api.post(url, {"is_suggestion": True, "quote": "Bonjour", "replacement": "Bonsoir"}, format="json").json()
    assert w.bob_api.post(f"{url}/{g['id']}", {"status": "accepted"}, format="json").status_code == 403
    assert w.alice_api.post(f"{url}/{g['id']}", {"status": "accepted"}, format="json").json()["status"] == "accepted"
    assert w.bob_api.post(f"{url}/{c['id']}", {"status": "resolved"}, format="json").json()["status"] == "resolved"
    assert w.alice_api.post(url, {"body": "tard", "parent_id": c["id"]}, format="json").status_code == 422
    assert Comment.objects.count() == 3


def test_rg16_hand_over(w):
    f = Folder.objects.create(entity=w.a, owner=w.alice, name="F")
    d, d2 = note(w, folder=f), note(w)
    with pytest.raises(PermissionDenied):
        s.hand_over(actor=w.bob, entity_id=w.a.pk, giver=w.alice, receiver=w.bob)
    boss = holder(PositionFactory(unit=w.unit, title="Chef"), "office.transfer_document", "office.view_document")
    owners = client(boss).get(f"{A}/hand-over?entity={w.a.pk}").json()["owners"]
    assert w.alice.pk in [o["id"] for o in owners] and "name" in owners[0] and owners[0]["documents"]
    assert client(w.bob).get(f"{A}/hand-over?entity={w.a.pk}").status_code == 403
    r = client(boss).post(f"{A}/hand-over?entity={w.a.pk}", {"from": w.alice.pk, "to": w.bob.pk}, format="json")
    assert r.json() == {"documents": 2}
    d.refresh_from_db()
    d2.refresh_from_db()
    assert d.owner_id == d2.owner_id == w.bob.pk and d2.folder.name.startswith("Documents")
    assert s.rank(d, w.alice) == 0 and s.rank(d, boss) == 0


# ── Home, integrations ────────────────────────────────────────────────────────────────────────
def test_f01_home_views_and_search(w):
    d = note(w, name="Budget", md="charges de janvier", tags=["été"])
    note(w, name="Autre")
    url = f"{A}/home?entity={w.a.pk}"
    r = w.alice_api.get(url).json()
    assert r["total"] == 2 and r["kinds"][0]["code"] == "note"
    assert len([t for t in r["templates"] if t["kind"] == "note"]) == 3
    w.alice_api.get(f"{A}/doc/{d.pk}")
    w.alice_api.post(f"{A}/doc/{d.pk}/do/star", {"starred": True}, format="json")
    for q in ("view=recent", "view=starred", "q=janvier", "q=été", "tag=été"):
        assert [x["name"] for x in w.alice_api.get(f"{url}&{q}").json()["documents"]] == ["Budget"], q
    assert w.bob_api.get(f"{url}&q=janvier").json()["total"] == 0


def test_new_from_template_and_markdown_access(w):
    from modules.office.models import Template
    t = Template.objects.get(entity=w.a, code="note-todo")
    r = w.alice_api.post(f"{A}/new?entity={w.a.pk}", {"template_id": t.pk}, format="json").json()
    assert r["name"] == "Liste à cocher" and "Première tâche" in r["excerpt"]
    url = f"{A}/documents/{r['id']}"
    assert w.alice_api.post(f"{url}/write-markdown", {"markdown": "## Suite", "append": True},
                            format="json").status_code == 200
    text = w.alice_api.post(f"{url}/read-text", {}, format="json").json()["result"]["text"]
    assert text.startswith("Première tâche") and text.endswith("Suite")


def test_markdown_round_trip():
    md = "# Titre\n\nUn **gras** et *ital*\n\n- a\n  - b\n- c\n\n1. x\n2. y\n\n- [x] ok\n- [ ] non\n\n" \
         "| A | B |\n| --- | --- |\n| 1 | 2 |\n\n> cite\n\n---\n"
    once = rt.to_markdown(rt.from_markdown(md))
    assert once == md.replace("\n---\n", "\n---\n") and rt.to_markdown(rt.from_markdown(once)) == once


# ── Board of the notes ────────────────────────────────────────────────────────────────────────
def board(w, api, **q):
    r = api.get(f"{A}/home", {"entity": w.a.pk, "view": "notes", **q})
    assert r.status_code == 200, r.content
    return r.json()["documents"]


def test_f17_board_pins_archive_and_labels_are_personal(w):
    a = note(w, name="A", md="- [x] pain\n- [ ] lait", tags=["Courses"])
    b = note(w, name="B", md="Deux")
    s.create(actor=w.alice, entity_id=w.a.pk, name="Word", kind="file")
    keep = lambda d, api=w.alice_api, **data: api.post(f"{A}/doc/{d.pk}/do/keep", data, format="json")  # noqa: E731
    assert [d["name"] for d in board(w, w.alice_api)] == ["B", "A"]
    assert keep(a, pinned=True).json()["pinned"]
    first = board(w, w.alice_api)[0]
    assert first["name"] == "A" and first["lines"] == [{"t": "pain", "done": True}, {"t": "lait", "done": False}]
    s.share(actor=w.alice, document=a, user_id=w.bob.pk, level="view")
    assert not board(w, w.bob_api)[0]["pinned"]
    assert keep(b, w.bob_api, pinned=True).status_code == 403
    keep(a, away=True)
    assert [d["name"] for d in board(w, w.alice_api)] == ["B"] and board(w, w.bob_api)
    away = board(w, w.alice_api, box="away")
    assert [d["name"] for d in away] == ["A"] and not away[0]["pinned"]
    r = w.alice_api.post(f"{A}/labels?entity={w.a.pk}", {"old": "Courses", "new": "Achats"}, format="json")
    assert r.json() == {"documents": 1} and Document.objects.get(pk=a.pk).tags == ["Achats"]
    s.relabel(w.bob, w.a.pk, "Achats", "")
    assert Document.objects.get(pk=a.pk).tags == ["Achats"]
    assert s.relabel(w.alice, w.a.pk, "Achats", "") == 1 and Document.objects.get(pk=a.pk).tags == []


def test_rg17_reminders_are_sent_once_and_repeated(w):
    from modules.notifications.models import Notification
    d = note(w, name="Loyer")
    url = f"{A}/doc/{d.pk}/do/keep"
    for bad in ({"remind_at": "hier"}, {"remind_at": "2020-01-01T08:00:00Z"},
                {"remind_at": (timezone.now() + dt.timedelta(days=1)).isoformat(), "repeat": "hour"}):
        assert w.alice_api.post(url, bad, format="json").status_code == 422
    soon = timezone.now() + dt.timedelta(minutes=1)
    r = w.alice_api.post(url, {"remind_at": soon.isoformat(), "repeat": "month"}, format="json")
    assert r.json()["repeat"] == "month" and board(w, w.alice_api, box="reminders")
    assert s.remind(w.a.pk) == 0
    past = timezone.now() - dt.timedelta(hours=1)
    d.marks.filter(user=w.alice).update(remind_at=past)
    assert (s.remind(w.a.pk), s.remind(w.a.pk)) == (1, 0)
    n = Notification.objects.get(event="office.reminder")
    assert n.recipient_id == w.alice.pk and "Loyer" in n.title and n.link == f"/office/{d.pk}"
    assert d.marks.get(user=w.alice).remind_at > timezone.now()
    d.marks.filter(user=w.alice).update(remind_at=past, repeat="")
    assert s.remind(w.a.pk) == 1 and d.marks.get(user=w.alice).remind_at is None


def test_rg17_the_last_day_of_a_short_month():
    from zoneinfo import ZoneInfo
    tz = timezone.get_current_timezone() or ZoneInfo("UTC")
    jan = dt.datetime(2027, 1, 31, 9, tzinfo=tz)
    assert timezone.localtime(s.next_time(jan, "month", jan)).day == 28
    assert timezone.localtime(s.next_time(jan, "month", jan + dt.timedelta(days=30))).strftime("%d/%m") == "31/03"
    assert s.next_time(jan, "", jan) is None


def test_f17_a_note_becomes_a_word_document(w):
    d = note(w, name="Idée")
    assert w.alice_api.post(f"{A}/doc/{d.pk}/do/duplicate", {"kind": "sheet"}, format="json").status_code == 422


def test_f17_a_quick_note_receives_its_picture(w):
    r = w.alice_api.post(f"{A}/new?entity={w.a.pk}", {
        "kind": "note", "name": "Photo", "tags": ["Chantier"], "color": "#fde2e2", "content": rt.from_markdown("Mur")},
        format="json").json()
    assert (r["tags"], r["color"]) == (["Chantier"], "#fde2e2")
    src = w.alice_api.post(f"{A}/doc/{r['id']}/assets", {"file": SimpleUploadedFile("a.png", PNG)}).json()["src"]
    content = {"type": "doc", "content": [
        {"type": "image", "attrs": {"src": src}}, *rt.from_markdown("Mur")["content"]]}
    url = f"{A}/doc/{r['id']}/do/fill"
    assert w.alice_api.post(url, {"content": content}, format="json").status_code == 200
    assert board(w, w.alice_api)[0]["picture"] == src and board(w, w.alice_api)[0]["lines"][0]["t"] == "Mur"
    Document.objects.filter(pk=r["id"]).update(seeded=True)
    assert w.alice_api.post(url, {"content": content}, format="json").status_code == 422


# ── F15: PDF/A, thumbnails ────────────────────────────────────────────────────────────────────────
def photo(fmt="PNG", size=(300, 200), **kw):
    import io

    from PIL import Image
    out = io.BytesIO()
    Image.new("RGB", size, "#c2410c").save(out, fmt, **kw)
    return out.getvalue()


def sent(w, name, data):
    return s.receive(actor=w.alice, entity_id=w.a.pk, file=SimpleUploadedFile(name, data), convert=False)


def pages(data):
    import pypdfium2 as pdfium
    return len(pdfium.PdfDocument(data))


def test_f15_a_note_is_exported_as_pdfa_with_its_text(w):
    import pypdfium2 as pdfium
    r = w.alice_api.get(f"{A}/doc/{note(w, md='Budget de Kribi : **12 %**').pk}/export/pdf")
    assert r.status_code == 200 and r["Content-Type"] == "application/pdf"
    assert b"pdfaid:part" in r.content
    assert "Budget de Kribi" in pdfium.PdfDocument(r.content)[0].get_textpage().get_text_range()


def test_f15_files_become_pdfa(w):
    plain, _lost = convert.to_pdfa(sent(w, "a.txt", "Première ligne\nSeconde".encode()))
    assert pages(plain) == 1
    two = photo("TIFF", save_all=True, append_images=[__import__("PIL.Image").Image.new("RGB", (100, 300))])
    assert pages(convert.to_pdfa(sent(w, "scan.tif", two))[0]) == 2
    assert convert.to_pdfa(sent(w, "deja.pdf", plain))[0] == plain                  # already PDF/A: untouched
    ordinary = plain.replace(b"pdfaid:part", b"pdfxid:part")
    again, _lost = convert.to_pdfa(sent(w, "simple.pdf", ordinary))
    assert again != ordinary and b"pdfaid:part" in again
    import pypdfium2 as pdfium
    assert "Seconde" in pdfium.PdfDocument(again)[0].get_textpage().get_text_range()


def test_rg18_refused_conversions(w, monkeypatch):
    with refuse("RG18"):
        convert.to_pdfa(sent(w, "son.mp3", b"ID3\x03" + b"0" * 60))
    monkeypatch.setattr("modules.office.pdf.MAX_PAGES", 1)
    with refuse("RG18"):
        convert.to_pdfa(note(w, md="Une ligne\n\n" * 300))


def test_f16_thumbnails(w):
    d = note(w, md="# Bonjour")
    r = w.alice_api.get(f"{A}/doc/{d.pk}/thumb")
    assert r.status_code == 200 and r["Content-Type"] == "image/webp" and r.content[8:12] == b"WEBP"
    assert w.bob_api.get(f"{A}/doc/{d.pk}/thumb").status_code in (403, 404)
    assert w.alice_api.get(f"{A}/doc/{sent(w, 'photo.png', photo()).pk}/thumb").status_code == 200
    assert w.alice_api.get(f"{A}/doc/{sent(w, 'son.mp3', b'ID3' + b'0' * 60).pk}/thumb").status_code == 404
