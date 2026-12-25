"""Module 8 v0.2 — history and indexed personal memory (docs/08-memoire.md, RG10–RG14)."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework.test import APIClient

from modules.ai_assistant import memory
from modules.ai_assistant import services as svc
from modules.ai_assistant.drivers import ChatResult
from modules.ai_assistant.models import Conversation, Memory
from modules.ai_assistant.tests.test_ai import Script
from omni import ai_tools

pytestmark = pytest.mark.django_db


def mem(org, line, user=None):
    return memory.run(user=user or org.user, entity_id=org.entity.pk, command=line)


def test_three_levels_index_titles_content(org):
    assert "remembered" in mem(org, 'mem add category=Archivage title="Plan de classement validé" '
                                    'text="Le conseil a validé le plan v2 le 12 décembre." keywords="plan,conseil"')
    mem(org, 'mem add category=preferences kind=preference title="Réponses courtes" text="Aller à l\'essentiel."')
    assert mem(org, "mem").splitlines() == ["archivage\t1", "preferences\t1"]
    titles = mem(org, "mem ls archivage")
    assert "Plan de classement validé" in titles and "12 décembre" not in titles        # level 2: titles only
    mid = Memory.objects.get(title="Plan de classement validé").pk
    assert mem(org, 'mem find "conseil plan"').startswith(f"{mid}\tarchivage")
    content = mem(org, f"mem get {mid}")
    assert "validé le plan v2" in content and Memory.objects.get(pk=mid).uses == 1       # level 3
    mem(org, f'mem set {mid} title="Plan v2 validé"')
    assert Memory.objects.get(pk=mid).title == "Plan v2 validé"
    assert mem(org, f"mem forget {mid}") == "forgotten" and not Memory.objects.filter(pk=mid).exists()
    two = mem(org, "mem\nmem ls preferences")
    assert two.startswith("$ mem\n") and "Réponses courtes" in two


def test_memory_is_personal_and_never_keeps_secrets(org):
    mem(org, 'mem add category=rh title="Entretien annuel" text="Prévu en janvier"')
    mid = Memory.objects.get().pk
    assert "no such memory" in mem(org, f"mem get {mid}", user=org.admin)
    assert mem(org, "mem", user=org.admin) == "memory is empty"
    for secret in ('text="mot de passe: azerty"', 'text="IBAN FR76 3000 6000 0112 3456 7890 189"',
                   'text="carte 4970 1012 3456 7890"'):
        assert "never remembered" in mem(org, f"mem add category=x title=t {secret}")
    assert Memory.objects.count() == 1


def test_only_the_categories_go_with_each_question(org):
    memory.remember(user=org.user, entity_id=org.entity.pk, category="réunions", title="Comité du lundi",
                    content="Le comité se tient chaque lundi à 8 h en salle B.")
    Script.replies = [ChatResult(text="Bonjour")]
    svc.send_message(user=org.user, conversation=svc.start_conversation(user=org.user, entity_id=org.entity.pk),
                     text="Salut")
    system = Script.seen[0]["messages"][0]["content"]
    assert "reunions(1)" in system and "salle B" not in system and "Comité" not in system
    assert "memory" in [t["name"] for t in Script.seen[0]["tools"]]
    out = ai_tools.get("memory").handler(user=org.user, entity_id=org.entity.pk, command="mem ls reunions")
    assert "Comité du lundi" in out["output"]


def test_a_conversation_is_summed_up_filed_and_remembered(org):
    conv = svc.start_conversation(user=org.user, entity_id=org.entity.pk)
    Script.replies = [ChatResult(text="La réunion est fixée au 15 à 9 h : @calendar/events/7"),
                      ChatResult(text="category: Réunions\ntitle: Préparer la réunion du 15\n"
                                      "summary: Réunion du 15 à 9 h créée (@calendar/events/7).\n"
                                      "memory: preference | préférences | Réunions le matin | Préfère 9 h\n"
                                      "memory: fact | rh | Code | mot de passe 1234")]
    svc.send_message(user=org.user, conversation=conv, text="Planifie la réunion du 15")
    conv = svc.close_conversation(user=org.user, conversation=conv)
    assert conv.category == "reunions" and conv.title == "Préparer la réunion du 15"
    assert "@calendar/events/7" in conv.summary
    kinds = dict(Memory.objects.filter(user=org.user).values_list("title", "kind"))
    assert kinds == {"Préparer la réunion du 15": "conversation", "Réunions le matin": "preference"}  # no secret
    calls = len(Script.seen)
    assert svc.close_conversation(user=org.user, conversation=conv).summarized_at              # not twice
    assert len(Script.seen) == calls
    assert memory.summarize_idle(timezone.now() + dt.timedelta(days=1)) == 0


def test_idle_conversations_are_summed_up_by_the_scheduler(org):
    conv = svc.start_conversation(user=org.user, entity_id=org.entity.pk)
    Script.replies = [ChatResult(text="Voici."), ChatResult(text="category: budget\ntitle: Budget 2027\n"
                                                                  "summary: Questions sur le budget 2027.")]
    svc.send_message(user=org.user, conversation=conv, text="Où en est le budget 2027 ?")
    assert memory.summarize_idle(timezone.now() + dt.timedelta(minutes=5)) == 0          # not idle yet (P10)
    assert memory.summarize_idle(timezone.now() + dt.timedelta(hours=1)) == 1
    assert Conversation.objects.get(pk=conv.pk).category == "budget"


def test_history_and_my_memory_api(org):
    api = APIClient()
    api.force_authenticate(org.user)
    Script.replies = [ChatResult(text="Le budget 2027 est voté.")]
    conv = svc.start_conversation(user=org.user, entity_id=org.entity.pk)
    svc.send_message(user=org.user, conversation=conv, text="Budget 2027 ?")
    svc.start_conversation(user=org.user, entity_id=org.entity.pk)
    found = api.get("/api/v1/ai/conversations", {"entity": org.entity.pk, "q": "voté"}).json()
    assert [c["id"] for c in found] == [conv.pk]
    assert api.patch(f"/api/v1/ai/conversations/{conv.pk}", {"title": "Budget"}, format="json").json()["title"] \
        == "Budget"
    r = api.post("/api/v1/ai/memories", {"entity": org.entity.pk, "category": "budget", "title": "Vote",
                                          "content": "Voté le 20"}, format="json")
    assert r.status_code == 201
    mine = api.get("/api/v1/ai/memories", {"entity": org.entity.pk}).json()
    assert mine["categories"] == [{"category": "budget", "count": 1}] and len(mine["data"]) == 1
    other = APIClient()
    other.force_authenticate(org.admin)
    assert other.get("/api/v1/ai/memories", {"entity": org.entity.pk}).json()["data"] == []   # never someone else's
    assert other.delete(f"/api/v1/ai/memories/{r.json()['id']}").status_code == 404
    assert api.patch(f"/api/v1/ai/memories/{r.json()['id']}", {"content": "Voté le 21"},
                     format="json").json()["content"] == "Voté le 21"
    assert api.delete(f"/api/v1/ai/memories/{r.json()['id']}").status_code == 204


def test_memory_can_be_switched_off(org):
    from omni.core import settings as st
    st.set_setting("ai_assistant", "memory.enabled", False, actor=org.admin, target_id=org.entity.pk)
    assert mem(org, "mem") == "memory is off"
    assert memory.index_line(org.user, org.entity.pk) == ""
    with pytest.raises(ValidationError):
        memory.remember(user=org.user, entity_id=org.entity.pk, category="x", title="")
