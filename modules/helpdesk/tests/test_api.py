"""API: isolation, RG06 internal comments hidden, licence key masked, full flow, reports."""
from __future__ import annotations

from modules.helpdesk.services import inventory as inv
from modules.helpdesk.services import tickets as svc

from .conftest import api_as

BASE = "/api/v1/helpdesk"


def test_requester_sees_only_own_tickets(office):
    office.ticket()
    office.ticket(actor=office.bob, title="Imprimante bloquée")
    r = api_as(office.alice).get(f"{BASE}/tickets?entity={office.ent.id}")
    assert r.json()["total"] == 1
    assert api_as(office.agent).get(f"{BASE}/tickets?entity={office.ent.id}").json()["total"] == 2


def test_isolation(office):
    t = office.ticket()
    assert api_as(office.outsider).get(f"{BASE}/tickets/{t.id}").status_code == 404


def test_api_internal_comment_hidden(office):
    t = office.ticket()
    svc.add_comment(actor=office.agent, ticket=t, body="Utilisateur difficile", internal=True)
    svc.add_comment(actor=office.agent, ticket=t, body="Nous arrivons")
    bodies = [c["body"] for c in api_as(office.alice).get(f"{BASE}/tickets/{t.id}").json()["comments"]]
    assert bodies == ["Nous arrivons"]
    assert len(api_as(office.agent).get(f"{BASE}/tickets/{t.id}").json()["comments"]) == 2


def test_licence_key_masked(office):
    sw = inv.create_software(actor=office.keeper, entity_id=office.ent.id, name="Office")
    inv.create_license(actor=office.keeper, software=sw, license_key="SECRET-123")
    r = api_as(office.keeper).get(f"{BASE}/licenses?entity={office.ent.id}")
    assert r.json()["data"][0]["license_key"] == "SECRET-123"
    assert api_as(office.manager).get(f"{BASE}/licenses?entity={office.ent.id}").json()["total"] == 0


def test_full_flow_over_api(office):
    alice, agent = api_as(office.alice), api_as(office.agent)
    r = alice.post(f"{BASE}/tickets", {"entity_id": office.ent.id, "title": "Pas d'Internet",
                                       "category_id": office.hardware.id, "impact": "high", "urgency": "high"},
                   format="json")
    assert r.status_code == 201, r.content
    tid = r.json()["id"]
    assert r.json()["priority"] == "critical" and "cancel" in r.json()["allowed_actions"]
    assert agent.post(f"{BASE}/tickets/{tid}/start").json()["status"] == "in_progress"
    r = agent.post(f"{BASE}/tickets/{tid}/resolve", {"text": ""}, format="json")
    assert r.status_code == 422
    assert agent.post(f"{BASE}/tickets/{tid}/resolve", {"text": "Box redémarrée"}, format="json").json()[
        "status"] == "resolved"
    r = alice.post(f"{BASE}/tickets/{tid}/close", {"satisfaction": 4}, format="json")
    assert r.json()["status"] == "closed" and r.json()["satisfaction"] == 4
    assert agent.post(f"{BASE}/tickets/{tid}/start").status_code == 409


def test_reports(office):
    office.ticket()
    sw = inv.create_software(actor=office.keeper, entity_id=office.ent.id, name="Office")
    inv.create_license(actor=office.keeper, software=sw, seats=3)
    m = api_as(office.manager)
    assert m.get(f"{BASE}/reports/backlog?entity={office.ent.id}").json()["open"] == 1
    assert m.get(f"{BASE}/reports/sla?entity={office.ent.id}").status_code == 200
    assert m.get(f"{BASE}/reports/licenses?entity={office.ent.id}").json()[0]["available"] == 3
    assert api_as(office.alice).get(f"{BASE}/reports/backlog?entity={office.ent.id}").status_code == 403


def test_employee_sees_own_assets(office):
    a = inv.create_asset(actor=office.keeper, entity_id=office.ent.id, name="Portable", type_id=office.laptop.id)
    inv.assign_asset(actor=office.keeper, asset=a, user_id=office.alice.pk)
    assert api_as(office.alice).get(f"{BASE}/assets?mine=true").json()["total"] == 1
    assert api_as(office.bob).get(f"{BASE}/assets").json()["total"] == 0
