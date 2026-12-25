"""Events (after commit, once, with data), audit journal, API contract, N+1, migrations."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.management import call_command
from django.db import connection, transaction

from modules.correspondence.models import Mail
from modules.correspondence.services import mail as svc
from omni.core.models import AuditLog
from omni.events import bus

from .conftest import TODAY, api_as


@pytest.fixture
def captured():
    seen: list[tuple[str, dict]] = []
    handlers = {e: (lambda ev, p: seen.append((ev, p))) for e in bus.catalog if e.startswith("mail.")}
    for e, h in handlers.items():
        bus.subscribe(e, h)
    yield seen
    for e, h in handlers.items():
        bus._handlers[e].remove(h)


def test_events_are_published_once_after_commit(town, register, captured, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        mail = register()
    assert captured == []  # nothing before commit
    for cb in callbacks:
        cb()
    assert [e for e, _ in captured] == ["mail.registered"]
    assert captured[0][1]["number"] == mail.number and captured[0][1]["actor_id"] == town.clerk.id


def test_rolled_back_registration_publishes_nothing(town, register, captured, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        try:
            with transaction.atomic():
                register()
                raise RuntimeError("rollback")
        except RuntimeError:
            pass
    assert captured == [] and Mail.objects.count() == 0


def test_a07_answer_emits_registered_then_answered(town, assigned, captured, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        svc.answer_mail(mail=assigned, actor=town.head_tech, subject="Re")
    assert [e for e, _ in captured] == ["mail.registered", "mail.answered"]


def test_every_action_is_journaled(town, assigned):
    svc.start_mail(mail=assigned, actor=town.head_tech)
    actions = list(AuditLog.objects.filter(object_id=str(assigned.id)).order_by("id").values_list("action", "actor"))
    assert actions == [("mail.registered", town.clerk.id), ("mail.assigned", town.chief.id),
                       ("mail.started", town.head_tech.id)]
    history = api_as(town.chief).get(f"/api/v1/correspondence/mails/{assigned.id}/history").json()
    assert [h["action"] for h in history] == ["mail.started", "mail.assigned", "mail.registered"]


# ── API contract ──────────────────────────────────────────────────────────────────────────
def test_api_register_then_full_cycle(town):
    chief, head = api_as(town.chief), api_as(town.head_tech)
    r = chief.post("/api/v1/correspondence/mails", {
        "entity_id": town.hall.id, "direction": "in", "correspondent_id": town.ministry.id,
        "subject": "Demande de rapport", "date": str(TODAY)}, format="json")
    assert r.status_code == 201, r.json()
    mail = r.json()
    assert mail["number"] == "IN-2026-00001" and "assign" in mail["allowed_actions"]
    url = f"/api/v1/correspondence/mails/{mail['id']}"
    assert chief.post(f"{url}/assign", {"unit_id": town.tech.id}, format="json").json()["status"] == "assigned"
    assert head.post(f"{url}/start").json()["status"] == "in_progress"
    reply = head.post(f"{url}/answer", {"subject": "Rapport transmis"}, format="json")
    assert reply.status_code == 201 and reply.json()["in_reply_to_number"] == "IN-2026-00001"
    assert head.post(f"{url}/close").json()["status"] == "closed"
    assert head.post(f"{url}/close").status_code == 409


def test_api_validation_errors_are_field_keyed_422(town):
    r = api_as(town.clerk).post("/api/v1/correspondence/mails", {
        "entity_id": town.hall.id, "direction": "in", "correspondent_id": None, "subject": ""}, format="json")
    assert r.status_code == 422
    assert {"correspondent", "subject"} <= set(r.json()["errors"])


def test_api_status_cannot_be_patched(town, register):
    mail = register()
    r = api_as(town.chief).patch(f"/api/v1/correspondence/mails/{mail.id}", {"status": "closed"}, format="json")
    assert r.status_code == 422 and "status" in r.json()["errors"]


def test_api_delete_is_not_offered(town, register):
    assert api_as(town.chief).delete(f"/api/v1/correspondence/mails/{register().id}").status_code == 405


def test_api_list_views_filters_and_pagination(town, register):
    for i in range(3):
        register(subject=f"Courrier {i}", due_on=TODAY + dt.timedelta(days=60))
    register(subject="Vieux", date=TODAY.replace(month=1), due_on=TODAY.replace(month=2))
    c = api_as(town.chief)
    page = c.get("/api/v1/correspondence/mails?limit=2&offset=0").json()
    assert (page["total"], page["limit"], len(page["data"])) == (4, 2, 2)
    overdue = c.get("/api/v1/correspondence/mails?view=overdue").json()
    assert [m["subject"] for m in overdue["data"]] == ["Vieux"]
    assert c.get("/api/v1/correspondence/mails?q=courrier").json()["total"] == 3


def test_api_list_has_no_n_plus_1(town, register, django_assert_max_num_queries):
    for i in range(15):
        register(subject=f"M{i}", confidential=i % 2 == 0)
    c = api_as(town.chief)
    with django_assert_max_num_queries(12):
        assert len(c.get("/api/v1/correspondence/mails?limit=50").json()["data"]) == 15


def test_openapi_schema_lists_transition_actions(town):
    schema = api_as(town.chief).get("/api/v1/schema?format=json").json()
    paths = schema["paths"]
    for action in ("assign", "due-date", "start", "answer", "close", "dismiss", "history"):
        assert f"/api/v1/correspondence/mails/{{id}}/{action}" in paths


# ── Migrations ────────────────────────────────────────────────────────────────────────────
@pytest.mark.django_db(transaction=True)
def test_migrations_are_reversible():
    call_command("migrate", "omni_correspondence", "zero", verbosity=0)
    assert "omni_correspondence_mail" not in connection.introspection.table_names()
    call_command("migrate", "omni_correspondence", verbosity=0)
    assert "omni_correspondence_mail" in connection.introspection.table_names()
