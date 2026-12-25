from __future__ import annotations

from .conftest import api_as


def test_catalogue_and_value(org):
    c = api_as(org.employee)
    codes = [i["code"] for i in c.get(f"/api/v1/dashboards/indicators?entity={org.ent.id}").json()["data"]]
    assert "test.sales" in codes and "test.backlog" not in codes
    assert c.get(f"/api/v1/dashboards/indicators/test.backlog?entity={org.ent.id}").status_code == 403
    r = api_as(org.manager).get(f"/api/v1/dashboards/indicators/test.backlog?entity={org.ent.id}&period=7d")
    assert r.status_code == 200 and r.json()["value"] == 5
    assert c.get(f"/api/v1/dashboards/indicators/test.sales?entity={org.other.id}").status_code == 422


def test_dashboard_flow(org):
    c = api_as(org.manager)
    r = c.post("/api/v1/dashboards/boards", {"entity_id": org.ent.id, "name": "Pilotage"}, format="json")
    assert r.status_code == 201, r.content
    did = r.json()["id"]
    assert "share" in r.json()["allowed_actions"]
    r = c.post(f"/api/v1/dashboards/boards/{did}/widgets", {"indicator": "test.backlog", "shape": "table"},
               format="json")
    assert r.status_code == 201 and r.json()["rows"][0] == {"k": "a", "v": 2}
    wid = r.json()["id"]
    assert c.post(f"/api/v1/dashboards/boards/{did}/widgets", {"indicator": "x.y"}, format="json").status_code == 422
    r = c.get(f"/api/v1/dashboards/boards/{did}")
    assert r.json()["widgets"][0]["value"] == "5" or r.json()["widgets"][0]["value"] == 5
    csv = c.get(f"/api/v1/dashboards/widgets/{wid}/csv")
    assert csv.status_code == 200 and csv.content.decode().splitlines()[0] == "k,v"
    assert c.patch(f"/api/v1/dashboards/widgets/{wid}", {"width": 2}, format="json").json()["width"] == 2
    assert api_as(org.employee).get(f"/api/v1/dashboards/boards/{did}").status_code in (403, 404)
    r = c.post(f"/api/v1/dashboards/boards/{did}/share", {"visibility": "entity"}, format="json")
    assert r.status_code == 200
    r = api_as(org.employee).get(f"/api/v1/dashboards/boards/{did}")
    assert r.status_code == 200 and r.json()["widgets"][0]["status"] == "restricted"
    assert r.json()["allowed_actions"] == ["copy"]
    assert api_as(org.employee).get(f"/api/v1/dashboards/widgets/{wid}/csv").status_code == 403
    assert api_as(org.employee).delete(f"/api/v1/dashboards/widgets/{wid}").status_code == 403
    listed = api_as(org.employee).get(f"/api/v1/dashboards/boards?entity={org.ent.id}").json()
    assert listed["total"] == 1
    assert api_as(org.outsider).get(f"/api/v1/dashboards/boards/{did}").status_code in (403, 404)


def test_home_and_set_default(org):
    c = api_as(org.employee)
    assert c.get(f"/api/v1/dashboards/home?entity={org.ent.id}").json() == {"id": None}
    did = c.post("/api/v1/dashboards/boards", {"entity_id": org.ent.id, "name": "Moi"}, format="json").json()["id"]
    assert c.post(f"/api/v1/dashboards/boards/{did}/set-default").status_code == 204
    assert c.get(f"/api/v1/dashboards/home?entity={org.ent.id}").json() == {"id": did}


def test_alerts_api(org):
    c = api_as(org.manager)
    r = c.post("/api/v1/dashboards/alerts", {"entity_id": org.ent.id, "indicator": "test.backlog",
                                             "operator": "gt", "threshold": "4"}, format="json")
    assert r.status_code == 201, r.content
    assert r.json()["recipient_ids"] == [org.manager.pk]
    assert c.get(f"/api/v1/dashboards/alerts?entity={org.ent.id}").json()["total"] == 1
    assert api_as(org.employee).get(f"/api/v1/dashboards/alerts?entity={org.ent.id}").json()["total"] == 0
    assert api_as(org.employee).post("/api/v1/dashboards/alerts", {
        "entity_id": org.ent.id, "indicator": "test.sales", "operator": "gt", "threshold": 1},
        format="json").status_code == 403


def test_usage_report_is_for_admins(org):
    assert api_as(org.manager).get(f"/api/v1/dashboards/reports/usage?entity={org.ent.id}").status_code == 403
    assert api_as(org.boss).get(f"/api/v1/dashboards/reports/usage?entity={org.ent.id}").json()["dashboards"] == 0
