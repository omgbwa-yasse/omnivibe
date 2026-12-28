import pytest

from addons.ai_a2a import services as s
from addons.ai_a2a.models import Delegation, Openness
from addons.ai_agents.models import Agent
from modules.ai_assistant.drivers import ChatResult
from modules.ai_assistant.tests.test_ai import Script, org  # noqa: F401
from omni import ai_tools


def _agent(org, owner, handle):  # noqa: F811
    return Agent.objects.create(entity=org.entity, owner=owner, name=handle, handle=handle, instructions="Résume.",
                                frequency="manual")


def test_tool_registered():
    assert ai_tools.get("delegate").module == "ai_a2a"


def test_owner_delegates_and_gets_answer(org):  # noqa: F811
    _agent(org, org.user, "veille")
    Script.replies = [ChatResult(text="Trois courriers urgents.", input_tokens=5, output_tokens=5)]
    out = s.delegate(user=org.user, entity_id=org.entity.pk, agent="@veille", task="Courriers du jour ?")
    assert "Trois courriers urgents." in out["output"]
    d = Delegation.objects.get()
    assert d.status == "done" and d.conversation_id and d.depth == 1
    assert "Tâche : Courriers du jour ?" in Script.seen[-1]["messages"][-1]["content"]


def test_colleague_refused_unless_opened(org):  # noqa: F811
    a = _agent(org, org.admin, "compta")
    out = s.delegate(user=org.user, entity_id=org.entity.pk, agent="compta", task="Solde ?")
    assert out["output"].startswith("Refused") and Delegation.objects.get().status == "refused"
    Openness.objects.create(agent=a, scope="entity")
    Script.replies = [ChatResult(text="OK", input_tokens=1, output_tokens=1)]
    assert "OK" in s.delegate(user=org.user, entity_id=org.entity.pk, agent="compta", task="Solde ?")["output"]


def test_no_loop(org):  # noqa: F811
    a = _agent(org, org.user, "boucle")
    token = s._chain.set((a.pk,))
    try:
        out = s.delegate(user=org.user, entity_id=org.entity.pk, agent="boucle", task="encore")
    finally:
        s._chain.reset(token)
    assert out["output"].startswith("Refused") and "boucle" in Delegation.objects.get().answer
