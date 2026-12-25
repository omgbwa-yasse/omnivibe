"""Module 140 — tagging the AI in conversations between colleagues (docs/04-mentions.md, RG09–RG13)."""
from __future__ import annotations

from decimal import Decimal

import pytest

from modules.ai_assistant import services as svc
from modules.ai_assistant.drivers import ChatResult, Driver, register
from modules.ai_assistant.models import AiModel, AiProvider, ToolCall, UsageProfile
from modules.ai_gateway import mentions
from modules.ai_gateway import services as g
from modules.ai_gateway.models import MentionJob
from modules.chat import services as chat
from modules.chat.models import Channel, Message, Reaction
from omni.core.models import AuditLog
from omni.core.permissions import PermissionDenied
from omni.testing import PositionFactory, holder
from omni.vertical_testing import client, module_perms, world

pytestmark = pytest.mark.django_db


class Script:
    replies: list = []
    seen: list = []


@register
class GatewayFakeDriver(Driver):
    code = "fake_gateway"

    def chat(self, *, model, messages, tools=None, temperature=0.2, max_tokens=1024) -> ChatResult:
        Script.seen.append(messages)
        return Script.replies.pop(0)

    def list_models(self):
        return ["fake"]


def tool(name, command):
    return ChatResult(text="", tool_calls=[{"id": f"c{len(Script.seen)}", "name": name,
                                            "arguments": {"command": command}}])


@pytest.fixture
def w():
    Script.replies, Script.seen = [], []
    w = world("ai_shell", "ai_gateway", "chat", "tasks")
    chat_perms = [p for p in module_perms("chat") if not p.endswith(("manage_channels", "moderate"))]
    ai = ["ai_assistant.use", "ai_shell.use_console"]
    w.alice = holder(PositionFactory(unit=w.unit, title="Alice"), *ai, *chat_perms, *g.manifest_perms("tasks"))
    w.bob = holder(PositionFactory(unit=w.unit, title="Bob"), *chat_perms)
    w.general = Channel.objects.get(entity=w.a, name="general")
    for u in (w.alice, w.bob):
        chat.join(w.general, u)
    provider = AiProvider.objects.create(entity=w.a, name="Local", driver="fake_gateway", base_url="http://x",
                                         is_local=True, last_check_ok=True)
    model = AiModel.objects.create(provider=provider, model_id="fake", supports_tools=True,
                                   input_price=Decimal("0"), output_price=Decimal("0"))
    UsageProfile.objects.filter(entity=w.a, code="chat").update(model=model)
    return w


def say(w, user, body, capture):
    with capture(execute=True):
        return chat.post(user=user, channel=w.general, body=body)


def bot_replies(w):
    return list(Message.objects.filter(channel=w.general, author__username__startswith="omni-ai-")
                .values_list("body", flat=True))


def test_tagged_in_a_channel_the_ai_reads_the_thread_and_answers(w, django_capture_on_commit_callbacks):
    say(w, w.bob, "La réunion de coordination est fixée à lundi.", django_capture_on_commit_callbacks)
    Script.replies = [tool("omni", "count chat/messages"), ChatResult(text="Il y a 2 messages dans #general.")]
    msg = say(w, w.alice, "@IA combien de messages ici ?", django_capture_on_commit_callbacks)
    job = MentionJob.objects.get()
    assert job.status == "done" and job.author == w.alice and not job.private
    prompt = Script.seen[0][-1]["content"]
    assert "réunion de coordination est fixée à lundi" in prompt and "combien de messages ici" in prompt
    assert bot_replies(w) == ["Il y a 2 messages dans #general."]
    reply = Message.objects.get(body="Il y a 2 messages dans #general.")
    assert reply.parent_id == msg.pk and reply.mentions == [w.alice.pk]
    assert set(Reaction.objects.filter(message=msg).values_list("emoji", flat=True)) == {"✅"}
    assert job.conversation.user == w.alice and job.conversation.origin["source"] == "chat"


def test_a_change_waits_for_the_author_then_is_answered(w, django_capture_on_commit_callbacks):
    Script.replies = [tool("omni_write", f'new chat/messages channel_id={w.general.pk} body="Ordre du jour : budget"')]
    say(w, w.alice, "@IA poste l'ordre du jour", django_capture_on_commit_callbacks)
    job = MentionJob.objects.get()
    assert job.status == "waiting"
    assert "confirm it in your assistant" in bot_replies(w)[0] and f"ai={job.conversation_id}" in bot_replies(w)[0]
    assert not Message.objects.filter(body="Ordre du jour : budget").exists()
    call = ToolCall.objects.get(conversation=job.conversation, status="pending")
    with pytest.raises(PermissionDenied):                                  # only the author decides
        svc.decide_tool(user=w.bob, call=call, confirm=True)
    Script.replies = [ChatResult(text="C'est posté : @chat/messages/1")]
    with django_capture_on_commit_callbacks(execute=True):
        svc.decide_tool(user=w.alice, call=call, confirm=True)
    job.refresh_from_db()
    assert job.status == "done" and Message.objects.filter(body="Ordre du jour : budget").exists()
    assert "C'est posté" in bot_replies(w)[-1]


def test_the_answer_is_private_when_others_cannot_see_the_data(w, django_capture_on_commit_callbacks):
    Script.replies = [tool("omni", "count tasks/tasks"), ChatResult(text="Vous avez 0 tâche.")]
    say(w, w.alice, "@IA combien de tâches ai-je ?", django_capture_on_commit_callbacks)
    job = MentionJob.objects.get()
    assert job.private and job.status == "done"
    assert "privately" in bot_replies(w)[0] and "0 tâche" not in " ".join(bot_replies(w))


def test_without_the_right_the_ai_declines(w, django_capture_on_commit_callbacks):
    say(w, w.bob, "@IA prépare la réunion", django_capture_on_commit_callbacks)
    job = MentionJob.objects.get()
    assert job.status == "failed" and "not allowed" in bot_replies(w)[0] and not Script.seen


def test_untagged_messages_and_the_ai_itself_are_ignored(w, django_capture_on_commit_callbacks):
    say(w, w.alice, "Bonjour à tous, voir avec l'IA plus tard", django_capture_on_commit_callbacks)
    say(w, w.alice, "écrivez à contact@IA.org", django_capture_on_commit_callbacks)
    with django_capture_on_commit_callbacks(execute=True):
        chat.ChannelMember.objects.get_or_create(entity=w.a, channel=w.general, user=mentions.bot(w.a.pk))
        Message.objects.create(entity=w.a, channel=w.general, author=mentions.bot(w.a.pk), body="@IA boucle ?",
                               created_by=mentions.bot(w.a.pk))
    assert not MentionJob.objects.exists()
    assert mentions.tags_ai("@ia peux-tu ?", w.a.pk) and not mentions.tags_ai("a@IA", w.a.pk)


def test_tagged_in_the_notes_of_a_record(w, django_capture_on_commit_callbacks):
    Script.replies = [ChatResult(text="Je m'en occupe.")]
    with django_capture_on_commit_callbacks(execute=True):
        r = client(w.alice).post(f"/api/v1/chat/channels/{w.general.pk}/history",
                                 {"text": "@IA prépare une rencontre sur ce canal"}, format="json")
    assert r.status_code == 200, r.content
    job = MentionJob.objects.get()
    assert job.source == "notes" and job.status == "done"
    notes = AuditLog.objects.filter(action="note", object_id=str(w.general.pk)).order_by("at")
    assert notes.last().actor.username.startswith("omni-ai-") and notes.last().data["text"] == "Je m'en occupe."
    assert "record: @chat/channels/" in Script.seen[0][-1]["content"]


def test_sources_and_switch_are_settings(w, django_capture_on_commit_callbacks):
    from omni.core.settings import set_setting
    from omni.testing import UserFactory
    set_setting("ai_gateway", "mention_sources", "notes", actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    say(w, w.alice, "@IA bonjour", django_capture_on_commit_callbacks)
    assert not MentionJob.objects.exists()
