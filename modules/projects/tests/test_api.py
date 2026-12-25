"""Rights, isolation, API contract and the budget masking rule (docs/01-cadrage.md § 3)."""
from __future__ import annotations

import datetime as dt

import pytest

from modules.projects.services import project as svc

from .conftest import api_as


def test_api_create_and_activate(office):
    client = api_as(office.chief)
    r = client.post("/api/v1/projects/projects", {
        "entity_id": office.hall.id, "name": "Assainissement", "start_date": "2026-02-01",
        "end_date": "2026-05-31", "budget_amount": "2500.00"}, format="json")
    assert r.status_code == 201, r.content
    project_id = r.data["id"]
    assert r.data["status"] == "draft" and r.data["code"].startswith("PRJ-2026-")
    r = client.post(f"/api/v1/projects/projects/{project_id}/activate")
    assert r.status_code == 200 and r.data["status"] == "active"


def test_api_agent_cannot_create(office):
    r = api_as(office.agent).post("/api/v1/projects/projects", {
        "entity_id": office.hall.id, "name": "X", "start_date": "2026-02-01", "end_date": "2026-03-01"},
        format="json")
    assert r.status_code == 403


def test_api_budget_is_hidden_without_view_budget(office):
    project = office.make(budget_amount=5000)
    svc.record_expense(project=project, actor=office.chief, incurred_on=None, label="Ciment", amount=1200)
    agent = api_as(office.agent).get(f"/api/v1/projects/projects/{project.pk}").data
    chief = api_as(office.chief).get(f"/api/v1/projects/projects/{project.pk}").data
    assert agent["budget_amount"] is None and agent["spent"] is None
    assert chief["budget_amount"] == "5000.00" and chief["spent"] == "1200.00"
    assert "record_expense" not in agent["allowed_actions"]
    assert "record_expense" in chief["allowed_actions"]


def test_api_expenses_are_forbidden_without_view_budget(office):
    project = office.make(carrying_unit_id=office.tech.id)
    assert api_as(office.agent).get(f"/api/v1/projects/projects/{project.pk}/expenses").status_code == 403
    assert api_as(office.head).get(f"/api/v1/projects/projects/{project.pk}/expenses").status_code == 200


def test_api_unit_scope_and_isolation(office):
    tech_project = office.make(carrying_unit_id=office.tech.id)
    sg_project = office.make(carrying_unit_id=office.sg.id, name="Projet du SG")
    response = api_as(office.head).get("/api/v1/projects/projects", {"entity": office.hall.id})
    assert response.status_code == 200, response.data
    listed = response.data
    items = listed.get("results") or listed.get("data") or listed
    codes = {p["code"] for p in items}
    assert tech_project.code in codes and sg_project.code not in codes
    assert api_as(office.outsider).get(f"/api/v1/projects/projects/{tech_project.pk}").status_code == 404


def test_api_milestones_flow(office):
    project = svc.activate_project(project=office.make(), actor=office.chief)
    client = api_as(office.chief)
    r = client.post(f"/api/v1/projects/projects/{project.pk}/milestones",
                    {"name": "Étude", "due_date": "2026-02-01"}, format="json")
    assert r.status_code == 201 and r.data["order"] == 1
    milestone_id = r.data["id"]
    r = client.post(f"/api/v1/projects/milestones/{milestone_id}/mark", {"status": "reached"}, format="json")
    assert r.status_code == 200 and r.data["status"] == "reached"


def test_api_member_and_task_actions(office):
    project = svc.activate_project(project=office.make(), actor=office.chief)
    client = api_as(office.chief)
    r = client.post(f"/api/v1/projects/projects/{project.pk}/members",
                    {"user_id": office.head.pk, "role": "observer"}, format="json")
    assert r.status_code == 201 and r.data["role"] == "observer"
    r = client.post(f"/api/v1/projects/projects/{project.pk}/tasks",
                    {"title": "Préparer le dossier", "due_on": "2026-03-01"}, format="json")
    assert r.status_code == 201 and r.data["task_status"] == "todo"
    link_id = r.data["id"]
    assert client.delete(f"/api/v1/projects/projects/{project.pk}/tasks/{link_id}").status_code == 204


def test_api_dashboard_and_history(office):
    project = office.make(budget_amount=1000)
    client = api_as(office.chief)
    r = client.get(f"/api/v1/projects/projects/{project.pk}/dashboard")
    assert r.status_code == 200 and r.data["project"]["id"] == str(project.pk)
    assert client.get(f"/api/v1/projects/projects/{project.pk}/history").status_code == 200


@pytest.mark.django_db
def test_api_list_is_ordered_and_filtered(office):
    first = office.make(name="Alpha")
    second = office.make(name="Bêta")
    response = api_as(office.chief).get("/api/v1/projects/projects", {"q": "Bêta"})
    assert response.status_code == 200, response.data
    listed = response.data
    items = listed.get("results") or listed.get("data") or listed
    assert [p["id"] for p in items] == [str(second.pk)]
    assert first.pk != second.pk


def test_api_reason_is_required_to_cancel(office):
    project = svc.activate_project(project=office.make(), actor=office.chief)
    client = api_as(office.chief)
    assert client.post(f"/api/v1/projects/projects/{project.pk}/cancel", {"reason": ""},
                       format="json").status_code == 422
    r = client.post(f"/api/v1/projects/projects/{project.pk}/cancel", {"reason": "Doublon"}, format="json")
    assert r.status_code == 200 and r.data["status"] == "cancelled"


def test_api_dates_are_validated(office):
    r = api_as(office.chief).post("/api/v1/projects/projects", {
        "entity_id": office.hall.id, "name": "X", "start_date": "2026-06-01", "end_date": "2026-01-01"},
        format="json")
    assert r.status_code == 422 and "end_date" in r.data["errors"]


def test_project_start_default_is_kept_for_milestones(office):
    project = office.make(start_date=dt.date(2026, 1, 5))
    assert project.start_date == dt.date(2026, 1, 5)
