"""Rights, personal data masking, isolation, events, API contract, N+1, migrations."""
from __future__ import annotations

import pytest
from django.core.management import call_command
from django.db import connection

from modules.contacts import permissions as P
from modules.contacts.selectors import allowed_actions, visible_contacts
from modules.contacts.services import contact as svc
from omni.core.models import Grant, Position
from omni.core.permissions import PermissionDenied
from omni.events import bus

from .conftest import api_as


# ── Rights ────────────────────────────────────────────────────────────────────────────────
def test_reader_cannot_create_or_edit(book):
    with pytest.raises(PermissionDenied):
        book.make("Intrus", actor=book.reader)
    with pytest.raises(PermissionDenied):
        svc.update_contact(contact=book.marie, actor=book.reader, changes={"city": "Kribi"})


def test_agent_cannot_archive_or_merge(book):
    with pytest.raises(PermissionDenied):
        svc.archive_contact(contact=book.marie, actor=book.agent)
    dup = book.make("Marie NGO BASSA", allow_duplicate=True)
    with pytest.raises(PermissionDenied):
        svc.merge_contacts(keep=book.marie, absorbed=dup, actor=book.agent)


def test_explicit_deny_beats_allow(book):
    position = Position.objects.get(title="Secrétaire général")
    Grant.objects.create(position=position, permission=P.MERGE, deny=True)
    dup = book.make("Marie NGO BASSA", allow_duplicate=True)
    with pytest.raises(PermissionDenied):
        svc.merge_contacts(keep=book.marie, absorbed=dup, actor=book.admin)


def test_isolation_between_entities(book):
    assert visible_contacts(book.outsider).count() == 0
    with pytest.raises(PermissionDenied):
        book.make("Intrus", actor=book.outsider)
    assert api_as(book.outsider).get(f"/api/v1/contacts/{book.marie.id}").status_code == 404


def test_allowed_actions(book):
    assert allowed_actions(book.admin, book.marie) == ["update", "archive", "merge"]
    assert allowed_actions(book.agent, book.marie) == ["update"]
    assert allowed_actions(book.reader, book.marie) == []
    archived = svc.archive_contact(contact=book.marie, actor=book.admin)
    assert allowed_actions(book.admin, archived) == ["restore"]


# ── Personal data ─────────────────────────────────────────────────────────────────────────
def test_personal_data_of_people_masked_without_right(book):
    as_reader = api_as(book.reader).get(f"/api/v1/contacts/{book.marie.id}").json()
    as_agent = api_as(book.agent).get(f"/api/v1/contacts/{book.marie.id}").json()
    assert as_reader["masked"] is True
    assert (as_reader["email"], as_reader["phone"], as_reader["address"], as_reader["notes"]) == ("", "", "", "")
    assert as_reader["name"] == "Marie Ngo Bassa"
    assert as_agent["masked"] is False and as_agent["email"] == "marie@example.cm"


def test_organization_details_are_not_personal(book):
    data = api_as(book.reader).get(f"/api/v1/contacts/{book.ministry.id}").json()
    assert data["masked"] is False and data["email"] == "contact@minfi.example.cm"


def test_masked_in_lists_too(book):
    rows = api_as(book.reader).get("/api/v1/contacts?kind=person").json()["data"]
    assert rows and all(r["email"] == "" for r in rows)


# ── Events ────────────────────────────────────────────────────────────────────────────────
def test_events_after_commit(book, django_capture_on_commit_callbacks):
    seen = []
    handler = lambda e, p: seen.append(e)  # noqa: E731
    for e in ("contact.created", "contact.merged", "contact.archived"):
        bus.subscribe(e, handler)
    try:
        with django_capture_on_commit_callbacks(execute=False) as callbacks:
            dup = book.make("Marie NGO BASSA", allow_duplicate=True)
            svc.merge_contacts(keep=book.marie, absorbed=dup, actor=book.admin)
        assert seen == []
        for cb in callbacks:
            cb()
        assert seen == ["contact.created", "contact.merged"]
    finally:
        for e in ("contact.created", "contact.merged", "contact.archived"):
            bus._handlers[e].remove(handler)


# ── API contract ──────────────────────────────────────────────────────────────────────────
def test_api_create_duplicate_flow(book):
    c = api_as(book.agent)
    body = {"entity_id": book.hall.id, "kind": "company", "name": "Ministere des finances"}
    r = c.post("/api/v1/contacts", body, format="json")
    assert r.status_code == 422 and r.json()["errors"]["duplicate_of"] == [str(book.ministry.id)]
    dups = c.get(f"/api/v1/contacts/duplicates?entity={book.hall.id}&name=Ministère des Finances").json()
    assert [d["name"] for d in dups] == ["Ministère des Finances"]
    r = c.post("/api/v1/contacts", {**body, "allow_duplicate": True}, format="json")
    assert r.status_code == 201 and r.json()["allowed_actions"] == ["update"]


def test_api_validation_errors(book):
    r = api_as(book.agent).post("/api/v1/contacts", {"entity_id": book.hall.id, "kind": "person", "name": "",
                                                     "email": "pas-un-courriel"}, format="json")
    assert r.status_code == 422 and {"name", "email"} <= set(r.json()["errors"])


def test_api_archive_restore_merge_history(book):
    c = api_as(book.admin)
    dup = book.make("Marie NGO BASSA", allow_duplicate=True)
    r = c.post(f"/api/v1/contacts/{book.marie.id}/merge", {"absorbed_id": str(dup.id)}, format="json")
    assert r.status_code == 200
    assert c.get(f"/api/v1/contacts/{dup.id}").json()["merged_into_name"] == "Marie Ngo Bassa"
    assert c.post(f"/api/v1/contacts/{dup.id}/restore").status_code == 409
    assert c.post(f"/api/v1/contacts/{book.marie.id}/archive").json()["state"] == "archived"
    assert c.post(f"/api/v1/contacts/{book.marie.id}/restore").json()["state"] == "active"
    actions = [h["action"] for h in c.get(f"/api/v1/contacts/{book.marie.id}/history").json()]
    assert actions[:3] == ["contact.restored", "contact.archived", "contact.merged"]


def test_api_list_filters(book):
    book.make("Paul Etoundi", tags=["Citoyen"], city="Bonapriso")
    svc.archive_contact(contact=book.marie, actor=book.admin)
    c = api_as(book.admin)
    names = lambda q: [x["name"] for x in c.get(f"/api/v1/contacts?{q}").json()["data"]]  # noqa: E731
    assert names("") == ["Ministère des Finances", "Paul Etoundi"]          # active only by default
    assert names("state=archived") == ["Marie Ngo Bassa"]
    assert names("state=all&kind=person") == ["Marie Ngo Bassa", "Paul Etoundi"]
    assert names("tag=Citoyen") == ["Paul Etoundi"]
    assert names("q=ministere") == ["Ministère des Finances"]               # accent-insensitive
    assert names("q=222 23 00") == ["Ministère des Finances"]               # phone digits


def test_api_delete_is_not_offered(book):
    assert api_as(book.admin).delete(f"/api/v1/contacts/{book.marie.id}").status_code == 405


def test_api_list_has_no_n_plus_1(book, django_assert_max_num_queries):
    for i in range(15):
        book.make(f"Personne {i}", company_id=book.ministry.id)
    with django_assert_max_num_queries(10):
        assert len(api_as(book.reader).get("/api/v1/contacts?limit=50").json()["data"]) == 17


def test_openapi_lists_transition_actions(book):
    paths = api_as(book.admin).get("/api/v1/schema?format=json").json()["paths"]
    for action in ("archive", "restore", "merge", "history"):
        assert f"/api/v1/contacts/{{id}}/{action}" in paths
    assert "/api/v1/contacts/duplicates" in paths


@pytest.mark.django_db(transaction=True)
def test_migrations_are_reversible():
    call_command("migrate", "omni_correspondence", "zero", verbosity=0)  # depends on contacts
    call_command("migrate", "omni_contacts", "zero", verbosity=0)
    assert "omni_contacts_contact" not in connection.introspection.table_names()
    call_command("migrate", verbosity=0)
    assert "omni_contacts_contact" in connection.introspection.table_names()
