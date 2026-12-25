"""API: rights, isolation between entities, transitions, reports."""
from __future__ import annotations

import datetime as dt

from modules.maintenance.services import work

from .conftest import api_as

BASE = "/api/v1/maintenance"


def test_isolation_other_entity_sees_nothing(plant):
    wo = plant.wo()
    client = api_as(plant.outsider)
    assert all(e["entity_id"] != plant.ent.id for e in client.get(f"{BASE}/equipment").json()["data"])
    assert client.get(f"{BASE}/work-orders/{wo.id}").status_code == 404


def test_employee_reports_but_cannot_see_the_fleet(plant):
    client = api_as(plant.employee)
    r = client.post(f"{BASE}/requests", {"entity_id": plant.ent.id, "description": "Fuite",
                                        "equipment_id": str(plant.pump.id)}, format="json")
    assert r.status_code == 201, r.content
    assert client.get(f"{BASE}/requests").json()["total"] == 1        # own request
    assert client.get(f"{BASE}/equipment?entity={plant.ent.id}").json()["total"] == 0


def test_full_corrective_flow_over_api(plant):
    req = work.create_request(actor=plant.employee, entity_id=plant.ent.id, description="Bruit anormal",
                              equipment_id=plant.pump.id)
    leader = api_as(plant.leader)
    r = leader.post(f"{BASE}/requests/{req.id}/accept", {"technician_id": plant.technician.pk,
                                                        "planned_start": "2026-12-22T08:00:00Z"}, format="json")
    assert r.status_code == 201, r.content
    wo_id = r.json()["id"]
    assert r.json()["status"] == "planned"
    tech = api_as(plant.technician)
    assert "start" in tech.get(f"{BASE}/work-orders/{wo_id}").json()["allowed_actions"]
    assert tech.post(f"{BASE}/work-orders/{wo_id}/start").json()["status"] == "in_progress"
    assert tech.post(f"{BASE}/work-orders/{wo_id}/labor", {"minutes": 45}, format="json").status_code == 201
    r = tech.post(f"{BASE}/work-orders/{wo_id}/complete", {"report": "Roulement changé"}, format="json")
    assert r.status_code == 422 and "failure_mode_id" in r.json()["errors"]
    from modules.maintenance.models import FailureCause, FailureMode, Remedy
    body = {"report": "Roulement changé",
            "failure_mode_id": FailureMode.objects.get(entity=plant.ent, code="vibration").id,
            "failure_cause_id": FailureCause.objects.get(entity=plant.ent, code="wear").id,
            "remedy_id": Remedy.objects.get(entity=plant.ent, code="replace").id}
    assert tech.post(f"{BASE}/work-orders/{wo_id}/complete", body, format="json").json()["status"] == "done"
    r = api_as(plant.manager).post(f"{BASE}/work-orders/{wo_id}/validate")
    assert r.status_code == 200 and r.json()["status"] == "validated"
    assert r.json()["request_id"] == str(req.id)


def test_forbidden_transition_is_409(plant):
    wo = plant.wo()
    r = api_as(plant.manager).post(f"{BASE}/work-orders/{wo.id}/validate")
    assert r.status_code == 409


def test_status_cannot_be_patched(plant):
    wo = plant.wo()
    r = api_as(plant.manager).patch(f"{BASE}/work-orders/{wo.id}", {"status": "validated"}, format="json")
    assert r.status_code == 422


def test_reports(plant):
    wo = plant.wo(kind="improvement")
    work.plan_work_order(actor=plant.manager, work_order=wo, technician_id=plant.technician.pk,
                         planned_start=dt.datetime(2026, 12, 21, tzinfo=dt.UTC))
    client = api_as(plant.manager)
    r = client.get(f"{BASE}/reports/backlog?entity={plant.ent.id}")
    assert r.json()["open"] == 1 and r.json()["by_status"] == {"planned": 1}
    for code in ("reliability", "preventive", "costs"):
        assert client.get(f"{BASE}/reports/{code}?entity={plant.ent.id}").status_code == 200
    assert api_as(plant.technician).get(f"{BASE}/reports/backlog?entity={plant.ent.id}").status_code == 403


def test_create_equipment_over_api(plant):
    r = api_as(plant.manager).post(f"{BASE}/equipment", {
        "entity_id": plant.ent.id, "name": "Chariot élévateur", "type_id": plant.machine.id,
        "site_id": str(plant.site.id), "serial_number": "CE-778"}, format="json")
    assert r.status_code == 201, r.content
    assert r.json()["code"] == "MACH-00002"
    r = api_as(plant.leader).post(f"{BASE}/equipment", {
        "entity_id": plant.ent.id, "name": "X", "type_id": plant.machine.id, "site_id": str(plant.site.id)},
        format="json")
    assert r.status_code == 403
