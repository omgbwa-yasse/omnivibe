"""Module 137 Workplaces: one test per rule (RG01–RG17) and the main acceptance criteria."""
import datetime as dt

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from modules.workplaces import services as s
from modules.workplaces.models import (
    Activity,
    Conversation,
    Document,
    Folder,
    Invitation,
    Member,
    MembershipRequest,
    Message,
    NodePermission,
    Participant,
    Topic,
    TopicPost,
    Workplace,
    WorkplaceTemplate,
)
from modules.workplaces.workflows import invitation_flow, request_flow, workplace_flow
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UserFactory, holder
from omni.vertical import BusinessRuleError
from omni.vertical_testing import (
    assert_contract,
    assert_defaults_idempotent,
    assert_isolated,
    client,
    module_perms,
    world,
)

M = "workplaces"
pytestmark = pytest.mark.django_db


@pytest.fixture
def w(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    w = world(M)
    perms = module_perms(M)
    w.alice = holder(PositionFactory(unit=w.unit, title="Alice"), *[p for p in perms if not p.endswith("view_all")])
    w.bob = holder(PositionFactory(unit=w.unit, title="Bob"), *[p for p in perms if not p.endswith("view_all")])
    w.carol = holder(PositionFactory(unit=w.unit, title="Carol"), *[p for p in perms if not p.endswith("view_all")])
    return w


def setp(w, key, value):
    set_setting(M, key, value, actor=UserFactory(is_superuser=True), target_id=w.a.pk)


def put(obj, actor, rules=None, validate=None):
    """The write path of the generic resource: actor stamps, rules, save."""
    created = obj.pk is None
    if created:
        obj.created_by = actor
    obj.updated_by = actor
    if validate:
        validate(obj)
    if rules:
        rules(obj, created)
    obj.save()
    return obj


def space(w, by=None, **kw):
    kw.setdefault("name", "Projet Alpha")
    return put(Workplace(entity=w.a, **kw), by or w.alice, s.workplace_rules, s.validate_workplace)


def join(wp, user, role="contributor", by=None):
    return put(Member(entity_id=wp.entity_id, workplace=wp, user=user, role=role), by or wp.owner, s.member_rules)


def upload(w, wp, by, name="note.txt", content=b"bonjour", folder=None):
    f = SimpleUploadedFile(name, content, content_type="text/plain")
    return put(Document(entity=w.a, workplace=wp, folder=folder, name=name, file=f), by, s.document_rules)


def code(exc):
    return exc.value.code if hasattr(exc.value, "code") else str(exc.value)


# ── Contract, defaults, isolation ─────────────────────────────────────────────────────────────
def test_contract_defaults_isolation(w):
    assert_contract(M)
    assert_defaults_idempotent(M, w.a)
    assert WorkplaceTemplate.objects.filter(entity=w.a).count() == 3
    wp = space(w, by=w.manager)
    assert_isolated(w.api_b, "workplaces/workplaces", wp.pk)


# ── SD02 Spaces ───────────────────────────────────────────────────────────────────────────────
def test_rg01_dates_and_colour(w):
    with pytest.raises(BusinessRuleError, match="RG01|date"):
        space(w, start_date=dt.date(2026, 5, 1), end_date=dt.date(2026, 4, 1))
    with pytest.raises(BusinessRuleError):
        space(w, color="rouge")


def test_rg02_rg15_owner_template_channel(w):
    assert_defaults_idempotent(M, w.a)
    tpl = WorkplaceTemplate.objects.get(entity=w.a, code="project")
    wp = space(w, template=tpl)
    assert Member.objects.get(workplace=wp, user=w.alice).role == "owner"
    assert set(Folder.objects.filter(workplace=wp).values_list("name", flat=True)) >= {"Cadrage", "Version finale"}
    assert Folder.objects.get(workplace=wp, name="Version finale").parent.name == "Livrables"
    assert Conversation.objects.filter(workplace=wp, kind="channel").count() == 1
    tpl.refresh_from_db()
    assert tpl.usage_count == 1
    assert Activity.objects.filter(workplace=wp, kind="created").exists()
    owner = Member.objects.get(workplace=wp, user=w.alice)
    owner.role = "admin"
    with pytest.raises(BusinessRuleError):
        put(owner, w.alice, s.member_rules)
    with pytest.raises(BusinessRuleError):
        join(wp, w.bob, role="owner")


def test_transfer_ownership(w):
    wp = space(w)
    join(wp, w.bob)
    s.transfer_ownership(wp, w.alice, {"user_id": w.bob.pk})
    assert Member.objects.get(workplace=wp, user=w.bob).role == "owner"
    assert Member.objects.get(workplace=wp, user=w.alice).role == "admin"
    wp.refresh_from_db()
    assert wp.owner == w.bob


def test_rg03_members_quota(w):
    wp = space(w, max_members=2)
    join(wp, w.bob)
    with pytest.raises(BusinessRuleError):
        join(wp, w.carol)


def test_rg05_only_admins_manage_members_and_lists_are_scoped(w):
    wp = space(w)
    join(wp, w.bob, role="viewer")
    with pytest.raises((PermissionDenied, BusinessRuleError)):
        join(wp, w.carol, by=w.bob)
    # Carol is not a member: the private space is hidden; Bob sees it.
    assert client(w.carol).get("/api/v1/workplaces/workplaces").json()["total"] == 0
    assert client(w.bob).get("/api/v1/workplaces/workplaces").json()["total"] == 1
    assert client(w.carol).get("/api/v1/workplaces/members").json()["total"] == 0
    # The manager has view_all.
    assert w.api.get("/api/v1/workplaces/workplaces").json()["total"] == 1


def test_rg06_suspended_space_is_read_only(w):
    wp = space(w)
    workplace_flow.run(wp, "suspend", actor=w.alice, data={"reason": "Audit"})
    wp.refresh_from_db()
    with pytest.raises(BusinessRuleError, match="RG06|read only|lecture"):
        upload(w, wp, w.alice)
    workplace_flow.run(wp, "reactivate", actor=w.alice)
    wp.refresh_from_db()
    upload(w, wp, w.alice)


# ── SD03 Invitations and requests ─────────────────────────────────────────────────────────────
def test_rg07_invitation_accept(w):
    wp = space(w)
    inv = put(Invitation(entity=w.a, workplace=wp, user=w.bob, role="editor"), w.alice, s.invitation_rules)
    assert inv.expires_at is not None
    with pytest.raises((BusinessRuleError, PermissionDenied)):
        invitation_flow.run(inv, "accept", actor=w.carol)
    invitation_flow.run(inv, "accept", actor=w.bob)
    assert Member.objects.get(workplace=wp, user=w.bob).role == "editor"
    with pytest.raises(BusinessRuleError):
        put(Invitation(entity=w.a, workplace=wp, user=w.bob), w.alice, s.invitation_rules)
    # Bob sees his own invitations even before joining another space.
    wp2 = space(w, name="Beta")
    put(Invitation(entity=w.a, workplace=wp2, user=w.carol), w.alice, s.invitation_rules)
    assert client(w.carol).get("/api/v1/workplaces/invitations").json()["total"] == 1


def test_rg08_membership_request(w):
    closed = space(w)
    with pytest.raises(BusinessRuleError):
        put(MembershipRequest(entity=w.a, workplace=closed, message="Svp"), w.bob, s.request_rules)
    open_ = space(w, name="Ouvert", visibility="entity")
    r = put(MembershipRequest(entity=w.a, workplace=open_, message="Svp"), w.bob, s.request_rules)
    with pytest.raises(BusinessRuleError):
        put(MembershipRequest(entity=w.a, workplace=open_), w.bob, s.request_rules)
    with pytest.raises((BusinessRuleError, PermissionDenied)):
        request_flow.run(r, "approve", actor=w.bob)
    request_flow.run(r, "approve", actor=w.alice)
    assert Member.objects.filter(workplace=open_, user=w.bob, is_active=True).exists()
    # An open space is listed to non-members.
    assert client(w.carol).get("/api/v1/workplaces/workplaces").json()["total"] == 1


# ── SD04 Documents ────────────────────────────────────────────────────────────────────────────
def test_rg04_size_and_storage_quota(w):
    wp = space(w)
    d = upload(w, wp, w.alice)
    wp.refresh_from_db()
    assert wp.storage_used == len(b"bonjour") and len(d.sha256) == 64
    setp(w, "max_file_mb", 1)
    with pytest.raises(BusinessRuleError, match="RG04|large|volumineux"):
        upload(w, wp, w.alice, name="big.bin", content=b"x" * (1024 * 1024 + 1))
    wp.max_storage_mb = 1
    wp.storage_used = 1024 * 1024 - 2
    wp.save(update_fields=["max_storage_mb", "storage_used"])
    with pytest.raises(BusinessRuleError):
        upload(w, wp, w.alice, name="b.txt", content=b"abc")


def test_rg11_versions_and_lock(w):
    wp = space(w)
    join(wp, w.bob, role="editor")
    v1 = upload(w, wp, w.alice)
    s.checkout(v1, w.bob)
    with pytest.raises(BusinessRuleError, match="RG11|edit"):
        upload(w, wp, w.alice)
    with pytest.raises(BusinessRuleError):
        s.checkout(v1, w.alice)
    s.checkin(v1, w.bob)
    v2 = upload(w, wp, w.alice, content=b"bonjour v2")
    v1.refresh_from_db()
    assert v2.version == 2 and v2.previous == v1 and not v1.is_current
    with pytest.raises(BusinessRuleError):
        s.checkout(v1, w.alice)
    # A forgotten lock is released after P09 hours.
    s.checkout(v2, w.bob)
    Document.objects.filter(pk=v2.pk).update(locked_at=timezone.now() - dt.timedelta(hours=30))
    v2.refresh_from_db()
    s.checkout(v2, w.alice)


def test_reader_cannot_upload(w):
    wp = space(w)
    join(wp, w.bob, role="viewer")
    with pytest.raises((PermissionDenied, BusinessRuleError)):
        upload(w, wp, w.bob)


def test_rg10_restricted_nodes(w):
    wp = space(w)
    join(wp, w.bob)
    m_carol = join(wp, w.carol)
    f = put(Folder(entity=w.a, workplace=wp, name="RH"), w.alice, s.folder_rules)
    Folder.objects.filter(pk=f.pk).update(restricted=True)
    assert client(w.bob).get("/api/v1/workplaces/folders").json()["total"] == 0
    assert client(w.alice).get("/api/v1/workplaces/folders").json()["total"] == 1
    put(NodePermission(entity=w.a, workplace=wp, folder=f, member=m_carol), w.alice, s.grant_rules)
    assert client(w.carol).get("/api/v1/workplaces/folders").json()["total"] == 1
    sub = Folder(entity=w.a, workplace=wp, parent=f, name="Paie")
    put(sub, w.alice, s.folder_rules)
    f.parent = sub
    with pytest.raises(BusinessRuleError):
        put(f, w.alice, s.folder_rules)


def test_rg09_share_link(w):
    wp = space(w)
    d = upload(w, wp, w.alice)
    with pytest.raises(BusinessRuleError, match="RG09|not allowed|autoris"):
        s.share(d, w.alice, {"days": 3})
    wp.allow_external_sharing = True
    wp.save(update_fields=["allow_external_sharing"])
    with pytest.raises(BusinessRuleError):
        s.share(d, w.alice, {"days": 999})
    r = s.share(d, w.alice, {"days": 3, "label": "Bailleur"})
    from rest_framework.test import APIClient
    anon = APIClient()
    res = anon.get(f"/api/v1/workplaces/shared/{r['token']}")
    assert res.status_code == 200 and b"".join(res.streaming_content) == b"bonjour"
    d.refresh_from_db()
    assert d.downloads == 1
    assert anon.get("/api/v1/workplaces/shared/faux").status_code == 404
    s.revoke(d.links.get(), w.alice)
    assert anon.get(f"/api/v1/workplaces/shared/{r['token']}").status_code == 404


def test_rg16_trash_restore_purge(w):
    wp = space(w)
    join(wp, w.bob, role="contributor")
    d = upload(w, wp, w.alice)
    with pytest.raises(PermissionDenied):
        s.trash(d, w.bob)
    s.trash(d, w.alice)
    assert client(w.alice).get("/api/v1/workplaces/documents").json()["total"] == 0
    s.restore(d, w.alice)
    s.trash(d, w.alice)
    Document.objects.filter(pk=d.pk).update(archived_at=timezone.now() - dt.timedelta(days=40))
    assert s.daily(w.a.pk)["purged"] == 1
    wp.refresh_from_db()
    assert wp.storage_used == 0 and not Document.objects.filter(pk=d.pk).exists()


# ── SD05 Conversations, forum, news ───────────────────────────────────────────────────────────
def test_rg12_conversations_and_mentions(w):
    wp = space(w)
    join(wp, w.bob)
    channel = Conversation.objects.get(workplace=wp, kind="channel")
    msg = put(Message(entity=w.a, conversation=channel, body=f"Bonjour @{w.bob.username}"), w.alice, s.message_rules)
    assert msg.mentions == [w.bob.pk] and msg.author == w.alice
    with pytest.raises(BusinessRuleError):
        put(Message(entity=w.a, conversation=channel, body="Intrus"), w.carol, s.message_rules)
    with pytest.raises(BusinessRuleError):
        put(Message(entity=w.a, conversation=channel, body="   "), w.bob, s.message_rules)
    msg.body = "modifié"
    with pytest.raises(BusinessRuleError):
        put(msg, w.bob, s.message_rules)
    dm = put(Conversation(entity=w.a, workplace=wp, kind="private", name="A-B"), w.alice, s.conversation_rules)
    assert Participant.objects.filter(conversation=dm, user=w.alice).exists()
    put(Participant(entity=w.a, conversation=dm, user=w.bob), w.alice, s.participant_rules)
    join(wp, w.carol)
    with pytest.raises(BusinessRuleError):
        put(Participant(entity=w.a, conversation=dm, user=w.carol), w.alice, s.participant_rules)
    with pytest.raises(BusinessRuleError):
        put(Message(entity=w.a, conversation=dm, body="Je lis ?"), w.carol, s.message_rules)


def test_rg13_locked_topic(w):
    wp = space(w)
    join(wp, w.bob)
    t = put(Topic(entity=w.a, workplace=wp, title="Calendrier", body="Dates ?"), w.alice, s.topic_rules)
    put(TopicPost(entity=w.a, topic=t, body="Lundi"), w.bob, s.topic_post_rules)
    t.is_locked = True
    put(t, w.alice, s.topic_rules)
    with pytest.raises(BusinessRuleError, match="RG13|locked|verrouill"):
        put(TopicPost(entity=w.a, topic=t, body="Mardi"), w.bob, s.topic_post_rules)


# ── SD06 Scheduled task ───────────────────────────────────────────────────────────────────────
def test_rg17_daily_expiry_and_archive(w):
    wp = space(w, start_date=dt.date(2026, 1, 1), end_date=dt.date(2026, 2, 1))
    inv = put(Invitation(entity=w.a, workplace=wp, user=w.bob), w.alice, s.invitation_rules)
    Invitation.objects.filter(pk=inv.pk).update(expires_at=timezone.now() - dt.timedelta(days=1))
    r = s.daily(w.a.pk)
    assert r["expired_invitations"] == 1 and r["archived"] == 1
    wp.refresh_from_db()
    assert wp.status == "archived"
    assert s.daily(w.a.pk) == {"expired_invitations": 0, "archived": 0, "purged": 0}


def test_api_create_space_and_dashboard(w):
    api = client(w.alice)
    r = api.post("/api/v1/workplaces/workplaces", {"entity_id": w.a.pk, "name": "Via API"}, format="json")
    assert r.status_code == 201, r.content
    body = r.json()
    assert body["number"].startswith("WP-") and body["owner_id"] == w.alice.pk
    assert Member.objects.filter(workplace_id=body["id"], user=w.alice, role="owner").exists()
    assert w.api.get("/api/v1/workplaces/_dashboard", {"entity": w.a.pk}).status_code == 200


def test_every_emitted_event_is_declared():
    import pathlib
    import re

    from omni.events import bus
    src = (pathlib.Path(__file__).parents[1] / "services.py").read_text(encoding="utf-8")
    names = {f"workplaces.{n}" for n in re.findall(r'emit\(P \+ "([a-z_.]+)"', src)}
    assert names and names <= set(bus.catalog), names - set(bus.catalog)
