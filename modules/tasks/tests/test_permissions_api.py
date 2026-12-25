"""Rights and roles, isolation, events, API contract, N+1, migrations."""
from __future__ import annotations

import pytest
from django.core.management import call_command
from django.db import connection

from modules.tasks.selectors import allowed_actions, visible_tasks
from modules.tasks.services import task as svc
from omni.core.permissions import PermissionDenied
from omni.events import bus

from .conftest import api_as


def test_visibility_scope_and_own_tasks(office):
    sg_task = office.make("Tâche du SG", unit_id=office.sg.id)
    tech_task = office.make("Tâche technique", unit_id=office.tech.id)
    mine = office.make("Pour l'agent", assignee_id=office.agent.pk, unit_id=office.sg.id)
    assert set(visible_tasks(office.head)) >= {tech_task} and sg_task not in visible_tasks(office.head)
    assert set(visible_tasks(office.agent)) == {mine}           # no view right: only own tasks
    assert visible_tasks(office.outsider).count() == 0


def test_head_cannot_act_outside_unit(office):
    sg_task = office.make(unit_id=office.sg.id)
    with pytest.raises(PermissionDenied):
        svc.complete_task(task=sg_task, actor=office.head)
    with pytest.raises(PermissionDenied):
        svc.cancel_task(task=sg_task, actor=office.head, reason="x")


def test_assignee_can_progress_but_not_cancel_others_task(office):
    t = office.make(assignee_id=office.agent.pk, unit_id=office.sg.id)
    assert set(allowed_actions(office.agent, t)) == {"start", "complete", "update", "add_subtask"}  # has add_task
    with pytest.raises(PermissionDenied):
        svc.cancel_task(task=t, actor=office.agent, reason="x")


def test_author_without_rights_can_cancel_own_task(office):
    t = office.make(actor=office.agent, assignee_id=office.agent.pk)
    assert svc.cancel_task(task=t, actor=office.agent, reason="Doublon").status == "cancelled"


def test_isolation_creation(office):
    with pytest.raises(PermissionDenied):
        office.make(actor=office.outsider)


def test_events_after_commit(office, django_capture_on_commit_callbacks):
    seen = []
    handler = lambda e, p: seen.append(e)  # noqa: E731
    for e in ("task.created", "task.completed"):
        bus.subscribe(e, handler)
    try:
        with django_capture_on_commit_callbacks(execute=False) as callbacks:
            svc.complete_task(task=office.make(), actor=office.chief)
        assert seen == []
        for cb in callbacks:
            cb()
        assert seen == ["task.created", "task.completed"]
    finally:
        for e in ("task.created", "task.completed"):
            bus._handlers[e].remove(handler)


# ── API ───────────────────────────────────────────────────────────────────────────────────
def test_api_cycle(office):
    c = api_as(office.chief)
    r = c.post("/api/v1/tasks", {"entity_id": office.hall.id, "title": "Préparer la séance", "unit_id": office.tech.id},
               format="json")
    assert r.status_code == 201, r.json()
    task = r.json()
    url = f"/api/v1/tasks/{task['id']}"
    sub = c.post("/api/v1/tasks", {"entity_id": office.hall.id, "title": "Convocations", "parent_id": task["id"]},
                 format="json").json()
    assert c.get(url).json()["subtasks_open"] == 1
    assert c.post(f"{url}/complete").status_code == 422           # open subtask
    c.post(f"/api/v1/tasks/{sub['id']}/complete")
    assigned = c.post(f"{url}/assign", {"assignee_id": office.head.pk}, format="json").json()
    assert assigned["assignee_id"] == office.head.pk
    head = api_as(office.head)
    assert head.post(f"{url}/start").json()["status"] == "in_progress"
    assert head.post(f"{url}/complete").json()["status"] == "done"
    assert head.post(f"{url}/complete").status_code == 409
    assert [h["action"] for h in c.get(f"{url}/history").json()][:2] == ["task.completed", "task.started"]


def test_api_scopes_and_filters(office):
    office.make("A moi", assignee_id=office.head.pk, unit_id=office.tech.id)
    office.make("Pour l'unité", unit_id=office.tech.id)
    done = office.make("Finie", unit_id=office.tech.id)
    svc.complete_task(task=done, actor=office.chief)
    head = api_as(office.head)
    titles = lambda q: sorted(t["title"] for t in head.get(f"/api/v1/tasks?entity={office.hall.id}&{q}").json()["data"])  # noqa: E731
    assert titles("scope=mine") == ["A moi"]
    assert titles("scope=unit") == ["A moi", "Pour l'unité"]
    assert titles("state=closed") == ["Finie"]


def test_api_status_cannot_be_patched_and_no_delete(office):
    t = office.make()
    c = api_as(office.chief)
    r = c.patch(f"/api/v1/tasks/{t.id}", {"status": "done"}, format="json")
    assert r.status_code == 422 and "status" in r.json()["errors"]
    assert c.delete(f"/api/v1/tasks/{t.id}").status_code == 405


def test_api_assignees(office):
    names = [m["id"] for m in api_as(office.chief).get(f"/api/v1/tasks/assignees?entity={office.hall.id}").json()]
    assert set(names) == {office.chief.pk, office.head.pk, office.agent.pk}
    assert api_as(office.outsider).get(f"/api/v1/tasks/assignees?entity={office.hall.id}").json() == []


def test_api_list_has_no_n_plus_1(office):
    """The query count must not grow with the number of rows (rights are cached per request)."""
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    def count(n: int) -> int:
        for i in range(n):
            office.make(f"T{i}", assignee_id=office.head.pk, unit_id=office.tech.id)
        with CaptureQueriesContext(connection) as ctx:
            api_as(office.chief).get("/api/v1/tasks?limit=100").json()
        return len(ctx.captured_queries)

    assert count(5) == count(15)


def test_openapi(office):
    paths = api_as(office.chief).get("/api/v1/schema?format=json").json()["paths"]
    for a in ("assign", "start", "complete", "cancel", "reopen", "history"):
        assert f"/api/v1/tasks/{{id}}/{a}" in paths


@pytest.mark.django_db(transaction=True)
def test_migrations_are_reversible():
    call_command("migrate", "omni_tasks", "zero", verbosity=0)
    assert "omni_tasks_task" not in connection.introspection.table_names()
    call_command("migrate", verbosity=0)
    assert "omni_tasks_task" in connection.introspection.table_names()
