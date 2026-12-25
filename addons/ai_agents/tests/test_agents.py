"""Scheduled agents: schedule, run in the owner's name, report, notification, privacy between colleagues."""

from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from addons.ai_agents import services as s
from addons.ai_agents.models import Agent, Run
from modules.ai_assistant.drivers import ChatResult
from modules.ai_assistant.tests.test_ai import Script, org  # noqa: F401
from modules.notifications.models import Notification
from omni.vertical_testing import client


def test_next_run_slots(org):  # noqa: F811
    a = Agent(frequency="weekly", hour=8, weekday=0)
    monday_9 = timezone.make_aware(dt.datetime(2026, 12, 21, 9))  # a Monday
    assert s.next_run(a, monday_9) == timezone.make_aware(dt.datetime(2026, 12, 28, 8))
    a.frequency = "daily"
    assert s.next_run(a, monday_9) == timezone.make_aware(dt.datetime(2026, 12, 22, 8))
    a.frequency = "monthly"
    assert s.next_run(a, monday_9) == timezone.make_aware(dt.datetime(2027, 1, 1, 8))


def test_agent_runs_reports_and_notifies(org):  # noqa: F811
    with pytest.raises(ValidationError):
        s.save_agent(user=org.user, entity_id=org.entity.pk, name="", instructions="")
    a = s.save_agent(user=org.user, entity_id=org.entity.pk, name="Retards", instructions="Liste les tâches en retard")
    assert a.next_run_at and a.next_run_at > timezone.now()

    Script.replies = [ChatResult(text="Aucune tâche en retard.", input_tokens=10, output_tokens=5)]
    Agent.objects.filter(pk=a.pk).update(next_run_at=timezone.now() - dt.timedelta(minutes=1))
    assert s.run_due() == 1
    run = Run.objects.get(agent=a)
    assert run.status == "done" and run.answer == "Aucune tâche en retard." and run.conversation_id
    assert "Liste les tâches en retard" in Script.seen[-1]["messages"][-1]["content"]
    n = Notification.objects.get(recipient=org.user, kind="ai_agent_run")
    assert n.link == f"/assistant?c={run.conversation_id}"
    assert Agent.objects.get(pk=a.pk).next_run_at > timezone.now()


def test_agents_are_personal(org):  # noqa: F811
    a = s.save_agent(user=org.user, entity_id=org.entity.pk, name="Veille", instructions="Résume")
    mine = client(org.user).get(f"/api/v1/ai_agents/agents?entity={org.entity.pk}").json()["data"]
    assert [x["id"] for x in mine] == [a.pk]
    assert client(org.admin).get(f"/api/v1/ai_agents/agents?entity={org.entity.pk}").json()["data"] == []
    assert client(org.admin).delete(f"/api/v1/ai_agents/agents/{a.pk}").status_code == 404


def test_tag_an_agent_in_the_assistant_and_in_threads(org):  # noqa: F811
    from addons.ai_agents import mentions as am
    from addons.ai_agents import services as s
    from modules.ai_assistant import mentions as ai_mentions
    from modules.ai_gateway import mentions as gw

    a = s.save_agent(user=org.user, entity_id=org.entity.pk, name="Veille courrier", instructions="Liste le courrier.",
                     frequency="manual")
    assert a.handle == "veille-courrier" and a.next_run_at is None  # on demand: never scheduled
    twin = s.save_agent(user=org.user, entity_id=org.entity.pk, name="Veille courrier", instructions="x")
    assert twin.handle == "veille-courrier-2"
    tasks = s.save_agent(user=org.user, entity_id=org.entity.pk, name="Tasks", instructions="x")
    assert tasks.handle == "agent-tasks"  # never the name of an app
    line = ai_mentions.extra_lines(org.user, org.entity.pk, "@veille-courrier fais le point")
    assert "Liste le courrier." in line and "Veille courrier" in line
    assert ai_mentions.extra_lines(org.reader, org.entity.pk, "@veille-courrier") == ""  # someone else's agent
    assert am.tags in gw.TAGGERS and gw.tags_ai("@veille-courrier vite", org.entity.pk, org.user.pk)
    assert not gw.tags_ai("@veille-courrier vite", org.entity.pk, org.reader.pk)
    sugg = ai_mentions.suggestions(org.user, org.entity.pk, kind="apps")["agents"]
    assert {"handle": "veille-courrier", "name": "Veille courrier"} in sugg
