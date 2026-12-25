"""Activity feed: creations, changes and deletions of any application, seen only by people of the entity."""
from __future__ import annotations

import pytest

from modules.notifications.models import Activity
from modules.tasks.tests.conftest import api_as, office  # noqa: F401 — shared fixture

pytestmark = pytest.mark.django_db(transaction=True)


def test_feed_logs_create_change_delete_and_is_partitioned(office):  # noqa: F811
    task = office.make("Rapport mensuel")
    row = Activity.objects.get(app="tasks", object_id=str(task.pk))
    assert row.action == "created" and row.entity_id == office.hall.id

    task.title = "Rapport mensuel v2"
    task.save()
    assert Activity.objects.filter(app="tasks", object_id=str(task.pk)).count() == 1  # burst merged
    assert Activity.objects.get(app="tasks", object_id=str(task.pk)).label.startswith("Rapport mensuel v2")

    pk = task.pk
    task.delete()
    assert Activity.objects.filter(app="tasks", object_id=str(pk), action="deleted").exists()

    body = api_as(office.chief).get("/api/v1/notifications/activity?app=tasks").json()
    assert "tasks" in [a["app"] for a in body["apps"]] and len(body["data"]) == 2
    assert all(r["entity"] != office.hall.name for r in api_as(office.outsider).get("/api/v1/notifications/activity").json()["data"])
