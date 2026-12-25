"""Add-on tasks_recurring: RG01–RG03 and API rights."""

import datetime as dt

import pytest

from addons.tasks_recurring import services as s
from addons.tasks_recurring.models import Rule
from modules.tasks.models import Task
from modules.tasks.services.task import complete_task
from modules.tasks.tests.conftest import office  # noqa: F401
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


def test_rg01_monthly_clamps_to_month_end():
    r = Rule(frequency="monthly", interval=1)
    assert s.advance(r, dt.date(2026, 1, 31)) == dt.date(2026, 2, 28)
    assert s.advance(Rule(frequency="weekly", interval=2), dt.date(2026, 1, 1)) == dt.date(2026, 1, 15)


def test_rg02_rg03_one_task_then_wait_for_completion(office):  # noqa: F811
    hall = office.hall
    rule = s.save_rule(
        entity_id=hall.pk,
        actor=office.chief,
        data={
            "title": "Relevé des compteurs",
            "frequency": "weekly",
            "next_on": "2026-03-02",
            "assignee": office.agent.pk,
        },
    )
    assert s.run(hall.pk, on=dt.date(2026, 3, 2)) == 1
    t = Task.objects.get(source_type="tasks_recurring")
    assert t.due_on == dt.date(2026, 3, 2) and t.assignee_id == office.agent.pk
    assert s.run(hall.pk, on=dt.date(2026, 3, 9)) == 0  # previous still open
    complete_task(task=t, actor=office.chief, system=True)
    assert s.run(hall.pk, on=dt.date(2026, 3, 16)) == 1
    rule.refresh_from_db()
    assert rule.created == 2 and rule.next_on == dt.date(2026, 3, 23)


def test_api_rights(office):  # noqa: F811
    api = client(office.chief)
    r = api.post(
        "/api/v1/tasks_recurring/rules",
        {"entity": office.hall.pk, "title": "Point hebdo"},
        content_type="application/json",
    )
    assert r.status_code == 201
    assert (
        api.post(
            "/api/v1/tasks_recurring/rules", {"entity": office.hall.pk, "title": ""}, content_type="application/json"
        ).status_code
        == 422
    )
    assert client(office.outsider).get(f"/api/v1/tasks_recurring/rules?entity={office.hall.pk}").status_code == 403
