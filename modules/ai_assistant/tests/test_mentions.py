"""Module 8 — « @app » and « __login » mentions in the assistant (modules/ai_assistant/mentions.py)."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from modules.ai_assistant import mentions
from modules.ai_assistant import services as svc
from modules.ai_assistant.drivers import ChatResult
from modules.ai_assistant.tests.test_ai import Script
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

pytestmark = pytest.mark.django_db


def _api(user):
    from rest_framework.authtoken.models import Token
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")
    return c


def test_suggestions_apps_and_people_of_visible_entities(org):
    stranger_entity = EntityFactory(name="Autre organisation")
    stranger = holder(PositionFactory(unit=UnitFactory(entity=stranger_entity), title="Caissier"))
    data = _api(org.user).get("/api/v1/ai/mentions", {"entity": org.entity.pk, "q": "tâ"}).json()
    assert any(a["name"] == "tasks" for a in data["apps"])
    assert all(a["name"] not in mentions.HIDDEN for a in data["apps"])
    people = data["people"]
    logins = [p["username"] for p in people]
    assert org.user.username not in logins                       # never oneself
    everyone = mentions.people(org.user, org.entity.pk)
    assert {org.admin.username, org.reader.username} <= {p["username"] for p in everyone}
    assert stranger.username not in {p["username"] for p in everyone}   # an entity the user cannot see
    assert all(p["same_organisation"] for p in everyone)


def test_own_organisation_comes_first(org, admin_user):
    other = EntityFactory(name="Quincaillerie")
    outsider = holder(PositionFactory(unit=UnitFactory(entity=other), title="Vendeur"))
    holder(PositionFactory(unit=UnitFactory(entity=org.entity), title="Zébulon"))
    listed = mentions.people(admin_user, org.entity.pk)            # a superuser sees every entity
    flags = [p["same_organisation"] for p in listed]
    assert flags == sorted(flags, reverse=True)
    assert outsider.username in {p["username"] for p in listed}


def test_mentions_reach_the_model_with_rights_unchanged(org):
    Script.replies = [ChatResult(text="ok", input_tokens=1, output_tokens=1)]
    conv = svc.start_conversation(user=org.user, entity_id=org.entity.pk)
    svc.send_message(user=org.user, conversation=conv, text=f"Point sur @tasks avec __{org.admin.username} @inconnu")
    system = Script.seen[-1]["messages"][0]["content"]
    assert "module « tasks »" in system and f"login {org.admin.username}" in system and "inconnu" not in system


def test_narrow_keeps_the_mentioned_apps_tools():
    tools = [{"name": "list_tasks"}, {"name": "list_mails"}, {"name": "memory"}]
    modules_of = {"list_tasks": "tasks", "list_mails": "correspondence", "memory": "ai_assistant"}
    kept = mentions.narrow(tools, [{"name": "tasks"}], modules_of)
    assert [t["name"] for t in kept] == ["list_tasks", "memory"]
    assert mentions.narrow(tools, [], modules_of) == tools
    assert mentions.narrow([{"name": "omni"}], [{"name": "tasks"}], {"omni": "ai_shell"}) == [{"name": "omni"}]


def test_symbols_are_settings_of_the_entity(org):
    from omni.core.settings import set_setting
    set_setting("ai_assistant", "mentions.app_sign", "#", actor=org.admin, target_id=org.entity.pk)
    set_setting("ai_assistant", "mentions.person_sign", "~", actor=org.admin, target_id=org.entity.pk)
    assert mentions.signs(org.entity.pk) == ("#", "~")
    apps, people = mentions.found(org.user, org.entity.pk, f"Voir #tasks et @tasks avec ~{org.admin.username}")
    assert [a["name"] for a in apps] == ["tasks"] and [p["username"] for p in people] == [org.admin.username]
    data = _api(org.user).get("/api/v1/ai/mentions", {"entity": org.entity.pk, "kind": "signs"}).json()
    assert data == {"signs": {"app": "#", "person": "~"}}
    set_setting("ai_assistant", "mentions.person_sign", "#", actor=org.admin, target_id=org.entity.pk)
    assert mentions.signs(org.entity.pk) == mentions.DEFAULT_SIGNS      # the same symbol twice: defaults
