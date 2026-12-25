"""Add-on chat_workplaces: list, read and answer the workspace conversations from the chat, with 137's rules."""
import pytest

from addons.chat_workplaces import services as cw
from modules.workplaces import services as s
from modules.workplaces.models import Conversation, Member, Message, Workplace
from modules.workplaces.tests.test_workplaces import join, put, space
from omni.core.permissions import PermissionDenied
from omni.testing import PositionFactory, holder
from omni.vertical_testing import client, module_perms, world

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    w = world("workplaces")
    perms = [p for p in module_perms("workplaces") if not p.endswith("view_all")]
    w.alice = holder(PositionFactory(unit=w.unit, title="Alice"), *perms)
    w.bob = holder(PositionFactory(unit=w.unit, title="Bob"), *perms)
    w.carol = holder(PositionFactory(unit=w.unit, title="Carol"), *perms)
    w.space = space(w)
    join(w.space, w.bob)
    w.channel = Conversation.objects.get(workplace=w.space, kind="channel")
    put(Message(entity=w.a, conversation=w.channel, body="Réunion demain"), w.alice, s.message_rules)
    return w


def test_member_sees_the_space_conversations(w):
    rows = list(cw.conversations(w.bob))
    assert [c.pk for c in rows] == [w.channel.pk]
    assert list(cw.conversations(w.carol)) == []            # not a member
    with pytest.raises(PermissionDenied):
        cw.readable(w.carol, w.channel.pk)


def test_reply_from_the_chat_follows_the_space_rules(w):
    m = cw.post(w.bob, w.channel, f"D'accord @{w.alice.username}")
    assert m.author == w.bob and m.mentions == [w.alice.pk]
    assert Message.objects.filter(conversation=w.channel).count() == 2
    Member.objects.filter(workplace=w.space, user=w.bob).update(role="viewer")
    with pytest.raises(Exception, match="RG12|part"):
        cw.post(w.bob, w.channel, "simple lecteur")


def test_archived_space_is_left_out(w):
    Workplace.objects.filter(pk=w.space.pk).update(status="archived")
    assert list(cw.conversations(w.bob)) == []


def test_api(w):
    c = client(w.bob)
    rows = c.get("/api/v1/chat_workplaces/conversations").json()
    assert rows[0]["workplace"]["name"] == w.space.name and rows[0]["last"]["body"] == "Réunion demain"
    r = c.post(f"/api/v1/chat_workplaces/conversations/{w.channel.pk}/messages", {"body": "Je serai là"},
               format="json")
    assert r.status_code == 201 and r.json()["mine"]
    data = c.get(f"/api/v1/chat_workplaces/conversations/{w.channel.pk}/messages").json()
    assert [m["body"] for m in data["messages"]] == ["Réunion demain", "Je serai là"]
    assert data["conversation"]["can_post"]
    assert client(w.carol).get(f"/api/v1/chat_workplaces/conversations/{w.channel.pk}/messages").status_code == 403
