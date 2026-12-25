"""Module 15 Internal chat: one test per rule (RG01–RG12) and the chat screen routes."""
import datetime as dt

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from modules.chat import services as s
from modules.chat.models import (
    Attachment,
    Channel,
    ChannelMember,
    Message,
    ModerationLog,
    Presence,
)
from modules.chat.workflows import channel_flow
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UnitFactory, UserFactory, holder
from omni.vertical import BusinessRuleError
from omni.vertical_testing import (
    assert_contract,
    assert_defaults_idempotent,
    assert_isolated,
    client,
    module_perms,
    world,
)

M = "chat"
pytestmark = pytest.mark.django_db


@pytest.fixture
def w(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    w = world(M)
    basic = [p for p in module_perms(M) if not p.endswith(("manage_channels", "moderate"))]
    w.alice = holder(PositionFactory(unit=w.unit, title="Alice"), *basic)
    w.bob = holder(PositionFactory(unit=w.unit, title="Bob"), *basic)
    w.carol = holder(PositionFactory(unit=w.unit, title="Carol"), *basic)
    return w


def setp(w, key, value):
    set_setting(M, key, value, actor=UserFactory(is_superuser=True), target_id=w.a.pk)


def put(obj, actor, rules=None, validate=None):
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


def channel(w, by=None, kind="public", name="projet-x"):
    return put(Channel(entity=w.a, kind=kind, name=name), by or w.alice, s.channel_rules, s.validate_channel)


def say(c, user, body="Bonjour", parent=None):
    return s.post(user=user, channel=c, body=body, parent_id=parent.pk if parent else None)


def add(c, user, by):
    return put(ChannelMember(entity_id=c.entity_id, channel=c, user=user), by, s.member_rules)


# ── Contract, defaults, isolation ─────────────────────────────────────────────────────────────
def test_contract_defaults_isolation(w):
    assert_contract(M)
    assert_defaults_idempotent(M, w.a)
    assert Channel.objects.filter(entity=w.a, name="general", kind="public").exists()
    c = channel(w)
    assert_isolated(w.api_b, "chat/channels", c.pk)


# ── SD01 Channels ─────────────────────────────────────────────────────────────────────────────
def test_rg01_names(w):
    c = channel(w, name="Équipe Projet")
    assert c.name == "équipe-projet"
    with pytest.raises(BusinessRuleError):
        channel(w, name="x")
    with pytest.raises(BusinessRuleError):
        channel(w, name="bad name!")
    ok = channel(w, name="comite_2027")
    assert ChannelMember.objects.get(channel=ok, user=w.alice).role == "admin"


def test_rg02_private_channel_invisible_even_to_admins(w):
    c = channel(w, kind="private", name="rh-confidentiel")
    say(c, w.alice, "Secret")
    ids = [x["id"] for x in client(w.bob).get("/api/v1/chat/channels").json()["data"]]
    assert c.pk not in ids
    assert client(w.bob).get("/api/v1/chat/messages").json()["total"] == 0
    assert w.api.get("/api/v1/chat/messages").json()["total"] == 0          # manager has every permission
    with pytest.raises(BusinessRuleError):
        say(c, w.bob)
    with pytest.raises((PermissionDenied, BusinessRuleError)):
        s.join(c, w.bob)
    add(c, w.bob, w.alice)
    assert client(w.bob).get("/api/v1/chat/messages").json()["total"] == 1


def test_rg03_rg12_join_post_announce_leave(w):
    c = channel(w)
    with pytest.raises(BusinessRuleError, match="RG03|Join|Rejoign"):
        say(c, w.bob)
    s.join(c, w.bob)
    say(c, w.bob, "Me voilà")
    with pytest.raises(BusinessRuleError):
        say(c, w.bob, "   ")
    with pytest.raises(PermissionDenied):
        channel(w, kind="announce", name="annonces")
    ann = channel(w, by=w.manager, kind="announce", name="annonces")
    s.join(ann, w.bob)
    with pytest.raises(BusinessRuleError):
        say(ann, w.bob, "Je poste ?")
    top = say(ann, w.manager, "Fermeture le 31/12")
    say(ann, w.bob, "Merci", parent=top)                                     # replies are allowed
    s.leave(c, w.bob)
    with pytest.raises(BusinessRuleError):                                   # last admin
        s.leave(c, w.alice)


def test_rg07_unit_channels_follow_the_chart(w):
    s.sync_unit_channels(w.a.pk)
    uc = Channel.objects.get(entity=w.a, kind="unit", unit=w.unit)
    members = set(uc.members.values_list("user_id", flat=True))
    assert {w.alice.pk, w.bob.pk, w.carol.pk} <= members
    with pytest.raises(BusinessRuleError):
        s.leave(uc, w.alice)
    other = UnitFactory(entity=w.a, name="Logistique")
    dave = holder(PositionFactory(unit=other, title="Dave"))
    uc.refresh_from_db()
    assert not uc.members.filter(user=dave).exists()
    assert Channel.objects.get(kind="unit", unit=other).members.filter(user=dave).exists()   # via the signal
    with pytest.raises(BusinessRuleError):
        channel(w, kind="unit", name="manuel")


def test_rg11_archived_channel_read_only(w):
    c = channel(w)
    channel_flow.run(c, "archive_channel", actor=w.alice, data={"reason": "Projet clos"})
    c.refresh_from_db()
    with pytest.raises(BusinessRuleError, match="RG11|archived|archiv"):
        say(c, w.alice)
    channel_flow.run(c, "reactivate", actor=w.alice)
    c.refresh_from_db()
    say(c, w.alice)


# ── SD02 Discussions ──────────────────────────────────────────────────────────────────────────
def test_rg08_direct_and_group(w):
    d1 = s.open_discussion(actor=w.alice, entity_id=w.a.pk, user_ids=[w.bob.pk])
    d2 = s.open_discussion(actor=w.bob, entity_id=w.a.pk, user_ids=[w.alice.pk])
    assert d1 == d2 and d1.kind == "direct"
    with pytest.raises(BusinessRuleError):
        add(d1, w.carol, w.alice)
    with pytest.raises(BusinessRuleError):
        s.open_discussion(actor=w.alice, entity_id=w.a.pk, user_ids=[w.outsider.pk])
    setp(w, "group_max", 3)
    g = s.open_discussion(actor=w.alice, entity_id=w.a.pk, user_ids=[w.bob.pk, w.carol.pk], name="Café")
    assert g.kind == "group" and g.members.count() == 3
    with pytest.raises(BusinessRuleError):
        add(g, w.manager, w.alice)
    with pytest.raises(BusinessRuleError):
        s.leave(d1, w.alice)


# ── SD03 Messages ─────────────────────────────────────────────────────────────────────────────
def test_unread_threads_mentions_and_notification_payload(w, django_capture_on_commit_callbacks):
    c = channel(w)
    s.join(c, w.bob)
    s.join(c, w.carol)
    with django_capture_on_commit_callbacks(execute=True) as cbs:
        m = say(c, w.alice, f"Bonjour @{w.bob.username}")
    assert m.mentions == [w.bob.pk]
    bob = ChannelMember.objects.get(channel=c, user=w.bob)
    assert (bob.unread, bob.mentions_unread) == (1, 1)
    assert ChannelMember.objects.get(channel=c, user=w.carol).mentions_unread == 0
    assert cbs
    r = say(c, w.bob, "Oui ?", parent=m)
    m.refresh_from_db()
    assert m.reply_count == 1 and r.parent == m
    s.mark_read(c, w.bob)
    assert ChannelMember.objects.get(channel=c, user=w.bob).unread == 0
    from modules.notifications.models import Notification
    n = Notification.objects.get(recipient=w.bob, kind="chat_message")
    assert n.link == f"/chat?channel={c.pk}" and not Notification.objects.filter(recipient=w.carol).exists()


def test_rg04_edit_and_delete_in_time(w):
    c = channel(w)
    s.join(c, w.bob)
    m = say(c, w.alice, "Brouillon")
    m.body = "Corrigé"
    put(m, w.alice, s.message_rules)
    m.refresh_from_db()
    assert m.edited_at
    m.body = "Pirate"
    with pytest.raises(BusinessRuleError):
        put(m, w.bob, s.message_rules)
    Message.objects.filter(pk=m.pk).update(created_at=timezone.now() - dt.timedelta(minutes=30))
    m.refresh_from_db()
    with pytest.raises(BusinessRuleError):
        s.delete_message(m, w.alice)
    n = say(c, w.alice, "À supprimer")
    s.delete_message(n, w.alice)
    n.refresh_from_db()
    assert n.deleted_at and n.body == ""
    assert s.serialize_message(n, w.bob)["state"] == "deleted"


def test_rg05_moderation_log(w):
    c = channel(w)
    m = say(c, w.alice, "Propos déplacé")
    with pytest.raises(PermissionDenied):
        s.hide(m, w.bob, {"reason": "x"})
    with pytest.raises(BusinessRuleError):
        s.hide(m, w.manager, {})
    s.hide(m, w.manager, {"reason": "Charte"})
    log = ModerationLog.objects.get(message=m, action="hide")
    assert log.excerpt == "Propos déplacé" and log.created_by == w.manager
    assert client(w.alice).get("/api/v1/chat/messages").json()["total"] == 0
    assert s.export_channel(c, w.manager, {})["messages"][0]["hidden"] is True
    s.unhide(m, w.manager, {"reason": "Erreur"})
    assert ModerationLog.objects.filter(action__in=["export", "unhide"]).count() == 2


def test_rg06_broadcast_in_large_channel(w):
    setp(w, "broadcast_min", 2)
    c = channel(w)
    s.join(c, w.bob)
    s.join(c, w.carol)
    with pytest.raises(BusinessRuleError, match="RG06|@channel"):
        say(c, w.bob, "@channel réunion !")
    m = say(c, w.alice, "@channel réunion !")
    assert m.mention_all
    assert ChannelMember.objects.get(channel=c, user=w.carol).mentions_unread == 1


def test_unit_mention(w):
    w.unit.code = "DSI"
    w.unit.save()
    c = channel(w)
    s.join(c, w.bob)
    m = say(c, w.alice, "Avis de la @DSI ?")
    assert w.bob.pk in m.mentions


def test_reactions_pins_saved(w):
    c = channel(w)
    s.join(c, w.bob)
    m = say(c, w.alice, "Bonne année")
    assert s.react(m, w.bob, {"emoji": "🎉"}) == {"🎉": 1}
    assert s.react(m, w.bob, {"emoji": "🎉"}) == {}
    with pytest.raises(PermissionDenied):
        s.pin(m, w.bob)
    s.pin(m, w.alice)
    m.refresh_from_db()
    assert m.is_pinned
    assert s.save_message(m, w.bob) == {"saved": True}
    assert client(w.bob).get("/api/v1/chat/saved").json()["total"] == 1
    assert client(w.alice).get("/api/v1/chat/saved").json()["total"] == 0


# ── SD04 Files ────────────────────────────────────────────────────────────────────────────────
def test_rg09_files(w):
    c = channel(w)
    m = say(c, w.alice, "Le plan")
    a = put(Attachment(entity=w.a, message=m, file=SimpleUploadedFile("plan.pdf", b"%PDF-1.4")), w.alice,
            s.attachment_rules)
    assert a.size == 8 and len(a.sha256) == 64 and a.filename == "plan.pdf"
    setp(w, "max_file_mb", 1)
    with pytest.raises(BusinessRuleError):
        put(Attachment(entity=w.a, message=m, file=SimpleUploadedFile("big.bin", b"x" * (1024 * 1024 + 1))),
            w.alice, s.attachment_rules)
    s.join(c, w.bob)
    with pytest.raises(BusinessRuleError):
        put(Attachment(entity=w.a, message=m, file=SimpleUploadedFile("b.txt", b"b")), w.bob, s.attachment_rules)


# ── SD05 Presence ─────────────────────────────────────────────────────────────────────────────
def test_presence_and_busy_people_not_notified(w, django_capture_on_commit_callbacks):
    s.set_presence(actor=w.bob, entity_id=w.a.pk, state="busy", message="En réunion")
    d = s.open_discussion(actor=w.alice, entity_id=w.a.pk, user_ids=[w.bob.pk])
    events = []
    from omni.events import bus
    bus.subscribe("chat.message.posted", lambda e, p: events.append(p))
    with django_capture_on_commit_callbacks(execute=True):
        say(d, w.alice, "Tu as un instant ?")
    assert events[-1]["recipient_ids"] == []
    s.set_presence(actor=w.bob, entity_id=w.a.pk, state="available")
    with django_capture_on_commit_callbacks(execute=True):
        say(d, w.alice, "Et maintenant ?")
    assert events[-1]["recipient_ids"] == [w.bob.pk]
    p = Presence.objects.get(entity=w.a, user=w.bob)
    assert s.visible_state(p) == "available"
    with pytest.raises(BusinessRuleError):
        s.set_presence(actor=w.bob, entity_id=w.a.pk, state="dort")


# ── SD07 Retention ────────────────────────────────────────────────────────────────────────────
def test_rg10_retention(w):
    c = channel(w)
    old = say(c, w.alice, "Ancien")
    kept = say(c, w.alice, "Épinglé")
    s.pin(kept, w.alice)
    Message.objects.filter(pk__in=[old.pk, kept.pk]).update(created_at=timezone.now() - dt.timedelta(days=400))
    assert s.daily(w.a.pk)["purged"] == 0                  # P07 = 0: kept forever
    setp(w, "retention_days", 365)
    assert s.daily(w.a.pk)["purged"] == 1
    assert Message.objects.filter(pk=kept.pk).exists()


# ── Chat screen routes ────────────────────────────────────────────────────────────────────────
def test_screen_routes(w):
    api = client(w.alice)
    c = channel(w)
    r = api.post("/api/v1/chat/post", {"entity_id": w.a.pk, "channel_id": c.pk, "body": "Salut"}, format="json")
    assert r.status_code == 201, r.content
    first = r.json()["id"]
    feed = api.get("/api/v1/chat/feed", {"entity": w.a.pk, "channel": c.pk}).json()
    assert feed["messages"][0]["body"] == "Salut" and feed["channel"]["can_post"]
    assert any(x["id"] == c.pk for x in feed["channels"])
    api.post("/api/v1/chat/post", {"entity_id": w.a.pk, "channel_id": c.pk, "body": "Deux"}, format="json")
    new = api.get("/api/v1/chat/feed", {"entity": w.a.pk, "channel": c.pk, "since": first}).json()["messages"]
    assert [m["body"] for m in new] == ["Deux"]
    b = client(w.bob)
    assert c.pk in [x["id"] for x in b.get("/api/v1/chat/browse", {"entity": w.a.pk}).json()["channels"]]
    o = b.post("/api/v1/chat/open", {"entity_id": w.a.pk, "user_ids": [w.alice.pk]}, format="json")
    assert o.status_code == 201 and o.json()["kind"] == "direct"
    people = b.get("/api/v1/chat/people", {"entity": w.a.pk, "q": w.alice.username}).json()["people"]
    assert people and people[0]["id"] == w.alice.pk
    b.post("/api/v1/chat/me/presence", {"entity_id": w.a.pk, "state": "away", "message": "Pause"}, format="json")
    pr = api.get("/api/v1/chat/me/presence", {"entity": w.a.pk, "users": str(w.bob.pk)}).json()
    assert pr["presence"][str(w.bob.pk)]["state"] == "away"
    priv = channel(w, kind="private", name="secret")
    assert b.get("/api/v1/chat/feed", {"entity": w.a.pk, "channel": priv.pk}).status_code in (403, 400)
    assert api.get("/api/v1/chat/_dashboard", {"entity": w.a.pk}).status_code == 200


def test_every_emitted_event_is_declared():
    import pathlib
    import re

    from omni.events import bus
    src = (pathlib.Path(__file__).parents[1] / "services.py").read_text(encoding="utf-8")
    names = {f"chat.{n}" for n in re.findall(r'emit\(P \+ "([a-z_.]+)"', src)}
    assert names and names <= set(bus.catalog), names - set(bus.catalog)
