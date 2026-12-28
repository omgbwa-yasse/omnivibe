"""Skills asked for by a screen (the website editor) are injected in full in the system prompt of that turn."""
from __future__ import annotations

import pytest

from modules.ai_assistant import services as svc
from modules.ai_assistant import skills
from modules.ai_assistant.drivers import ChatResult
from modules.ai_assistant.tests.test_ai import Script

pytestmark = pytest.mark.django_db


def _provider(entity_id):
    return [skills.SystemSkill("demo-design", "Direction artistique de démonstration.", "JETON-SECRET-DE-TEST")]


@pytest.fixture
def provided():
    skills.register_provider(_provider)
    yield
    skills.PROVIDERS.remove(_provider)


def test_a_provided_skill_is_listed_and_readable(org, provided):
    assert "demo-design" in skills.index_line(org.user, org.entity.pk)
    assert skills.find(org.user, org.entity.pk, "demo-design").content == "JETON-SECRET-DE-TEST"


def test_skills_asked_by_a_screen_are_injected_and_reported(org, provided):
    Script.replies = [ChatResult(text="Fait")]
    conv = svc.start_conversation(user=org.user, entity_id=org.entity.pk)
    svc.send_message(user=org.user, conversation=conv, text="Génère le site", skills=["demo-design", "inconnue"])
    system = Script.seen[0]["messages"][0]["content"]
    assert '<skill name="demo-design">' in system and "JETON-SECRET-DE-TEST" in system
    asked = conv.messages.filter(role="user").first()
    assert asked.data["skills_loaded"] == ["demo-design"]


def test_without_skills_nothing_is_injected(org, provided):
    Script.replies = [ChatResult(text="Bonjour")]
    svc.send_message(user=org.user, conversation=svc.start_conversation(user=org.user, entity_id=org.entity.pk),
                     text="Salut")
    assert "JETON-SECRET-DE-TEST" not in Script.seen[0]["messages"][0]["content"]
